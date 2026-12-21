package arcadedbgrpc

import (
	"context"
	"testing"

	"google.golang.org/grpc"

	"github.com/ArcadeData/arcadedb-drivers/go/arcadedbgrpc/generated"
)

type facetsService struct {
	generated.UnimplementedArcadeDbServiceServer
}

func (facetsService) StreamQuery(_ *generated.StreamQueryRequest, s grpc.ServerStreamingServer[generated.QueryResult]) error {
	if err := s.Send(&generated.QueryResult{Records: []*generated.GrpcRecord{{Rid: "#1:0"}}}); err != nil {
		return err
	}
	return s.Send(&generated.QueryResult{IsLastBatch: true, Facets: &generated.GrpcFacets{Exact: true, Patched: 1}})
}

func TestStreamQueryHandsTerminalFacetsToOnFacets(t *testing.T) {
	c := newFake(t, facetsService{}, nil)
	var seen []*generated.GrpcFacets
	req := &generated.StreamQueryRequest{Database: "db", Query: "SELECT FROM V FACETS tags TERMS"}
	rows := 0
	for _, err := range c.StreamQuery(context.Background(), req, OnFacets(func(f *generated.GrpcFacets) { seen = append(seen, f) })) {
		if err != nil {
			t.Fatal(err)
		}
		rows++
	}
	if rows != 1 || len(seen) != 1 || seen[0].GetPatched() != 1 {
		t.Fatalf("rows = %d, facets = %v", rows, seen)
	}
}
