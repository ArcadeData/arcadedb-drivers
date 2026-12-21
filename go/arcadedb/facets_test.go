package arcadedb

import (
	"context"
	"encoding/json"
	"net/http"
	"os"
	"path/filepath"
	"reflect"
	"slices"
	"strings"
	"testing"
)

const facetsJSON = `{"meta":{"exact":true,"patched":0,"lagMs":0},"tags":{"source":"scan","type":"terms","buckets":[{"value":"a","count":1}],"missing":0,"otherCount":0}}`

func wantFacets(t *testing.T) map[string]any {
	t.Helper()
	var want map[string]any
	if err := json.Unmarshal([]byte(facetsJSON), &want); err != nil {
		t.Fatal(err)
	}
	return want
}

func TestCommandReturnsFacets(t *testing.T) {
	srv := fakeServer(t, func(w http.ResponseWriter, _ *http.Request) {
		writeJSON(w, `{"result":[],"limit":1,"returned":0,"truncated":false,"facets":`+facetsJSON+`}`)
	})
	env, err := srv.DB("d").Command(context.Background(), SQL, "SELECT FROM V FACETS tags TERMS", nil)
	if err != nil {
		t.Fatal(err)
	}
	if !reflect.DeepEqual(env.Facets, wantFacets(t)) {
		t.Fatalf("Facets = %v", env.Facets)
	}
}

func TestStreamTrailerCarriesFacets(t *testing.T) {
	ev, ok, err := decodeStreamLine([]byte(`{"stats":{"limit":1,"returned":0,"truncated":false,"facets":`+facetsJSON+`}}`), "")
	if err != nil || !ok {
		t.Fatal(ok, err)
	}
	if !reflect.DeepEqual(ev.Stats.Facets, wantFacets(t)) {
		t.Fatalf("Facets = %v", ev.Stats.Facets)
	}
}

// The wrappers copy an explicit list of fields, so a property added by a contract refresh is
// silently dropped unless something compares the list with the contract (as facets was).
func TestWrappersSurfaceEveryPropertyOfTheContract(t *testing.T) {
	files, err := filepath.Glob("../../contracts/arcadedb-openapi-*.json")
	if err != nil || len(files) != 1 {
		t.Fatal(files, err)
	}
	raw, err := os.ReadFile(files[0])
	if err != nil {
		t.Fatal(err)
	}
	type schema struct {
		Properties map[string]struct {
			Properties map[string]any `json:"properties"`
		} `json:"properties"`
	}
	var contract struct {
		Components struct {
			Schemas map[string]schema `json:"schemas"`
		} `json:"components"`
	}
	if err := json.Unmarshal(raw, &contract); err != nil {
		t.Fatal(err)
	}
	fields := func(v any) []string {
		var out []string
		for _, f := range reflect.VisibleFields(reflect.TypeOf(v)) {
			out = append(out, strings.ToLower(f.Name))
		}
		slices.Sort(out)
		return out
	}
	lowered := func(names []string) []string {
		for i, n := range names {
			names[i] = strings.ToLower(n)
		}
		slices.Sort(names)
		return names
	}
	var response, stats []string
	for name := range contract.Components.Schemas["QueryResponse"].Properties {
		response = append(response, name)
	}
	for name := range contract.Components.Schemas["NdJsonQueryEvent"].Properties["stats"].Properties {
		stats = append(stats, name)
	}
	if got, want := fields(QueryEnvelope{}), lowered(response); !slices.Equal(got, want) {
		t.Errorf("QueryEnvelope fields %v, contract %v", got, want)
	}
	if got, want := fields(StreamStats{}), lowered(stats); !slices.Equal(got, want) {
		t.Errorf("StreamStats fields %v, contract %v", got, want)
	}
}
