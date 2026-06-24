"""Graph-based fraud analysis using provider-member bipartite networks."""

from __future__ import annotations

from pathlib import Path

import networkx as nx
import pandas as pd


def get_project_root() -> Path:
    """Return the project root directory."""
    return Path(__file__).resolve().parents[2]


def build_bipartite_graph(claims: pd.DataFrame) -> nx.Graph:
    """Build a bipartite graph with providers and members connected by claims."""
    print("[graph_analysis] Building bipartite provider-member graph...")
    graph = nx.Graph()

    for _, row in claims.iterrows():
        provider_node = f"provider:{row['provider_id']}"
        member_node = f"member:{row['member_id']}"
        weight = float(row.get("paid_amount", 0.0))

        graph.add_node(provider_node, bipartite=0, node_type="provider")
        graph.add_node(member_node, bipartite=1, node_type="member")

        if graph.has_edge(provider_node, member_node):
            graph[provider_node][member_node]["weight"] += weight
            graph[provider_node][member_node]["claim_count"] += 1
        else:
            graph.add_edge(
                provider_node,
                member_node,
                weight=weight,
                claim_count=1,
            )

    print(
        f"[graph_analysis] Graph: {graph.number_of_nodes():,} nodes, "
        f"{graph.number_of_edges():,} edges."
    )
    return graph


def compute_centrality(graph: nx.Graph) -> pd.DataFrame:
    """Compute degree and betweenness centrality for all graph nodes."""
    print("[graph_analysis] Computing centrality metrics...")
    degree = nx.degree_centrality(graph)
    betweenness = nx.betweenness_centrality(graph, weight="weight")

    records: list[dict[str, object]] = []
    for node in graph.nodes():
        node_type, entity_id = node.split(":", 1)
        records.append(
            {
                "entity_id": entity_id,
                "entity_type": node_type,
                "degree_centrality": degree.get(node, 0.0),
                "betweenness_centrality": betweenness.get(node, 0.0),
            }
        )

    return pd.DataFrame(records)


def flag_suspicious_clusters(claims: pd.DataFrame, window_days: int = 30) -> pd.DataFrame:
    """Flag providers/members with suspicious 30-day billing or visit patterns."""
    print("[graph_analysis] Flagging suspicious provider-member clusters...")
    df = claims.copy()
    max_date = df["claim_date"].max()
    window_start = max_date - pd.Timedelta(days=window_days)
    recent = df[df["claim_date"] >= window_start]

    provider_members = (
        recent.groupby("provider_id")["member_id"]
        .nunique()
        .reset_index(name="unique_members_30d")
    )
    provider_members["super_biller_flag"] = (
        provider_members["unique_members_30d"] >= 50
    ).astype(int)

    member_providers = (
        recent.groupby("member_id")["provider_id"]
        .nunique()
        .reset_index(name="unique_providers_30d")
    )
    member_providers["doctor_shopping_flag"] = (
        member_providers["unique_providers_30d"] >= 5
    ).astype(int)

    provider_flags = provider_members.rename(
        columns={"provider_id": "entity_id"}
    )
    provider_flags["entity_type"] = "provider"
    provider_flags["cluster_flag"] = provider_flags["super_biller_flag"]

    member_flags = member_providers.rename(columns={"member_id": "entity_id"})
    member_flags["entity_type"] = "member"
    member_flags["cluster_flag"] = member_flags["doctor_shopping_flag"]

    flags = pd.concat(
        [
            provider_flags[
                [
                    "entity_id",
                    "entity_type",
                    "cluster_flag",
                    "unique_members_30d",
                    "super_biller_flag",
                ]
            ],
            member_flags[
                [
                    "entity_id",
                    "entity_type",
                    "cluster_flag",
                    "unique_providers_30d",
                    "doctor_shopping_flag",
                ]
            ],
        ],
        ignore_index=True,
    )

    n_provider_flags = provider_flags["super_biller_flag"].sum()
    n_member_flags = member_flags["doctor_shopping_flag"].sum()
    print(f"[graph_analysis] Super-biller providers flagged: {n_provider_flags}")
    print(f"[graph_analysis] Doctor-shopping members flagged: {n_member_flags}")
    return flags


def merge_graph_with_if(
    centrality: pd.DataFrame,
    cluster_flags: pd.DataFrame,
    if_scores: pd.DataFrame,
) -> pd.DataFrame:
    """Merge graph centrality, cluster flags, and Isolation Forest scores for providers."""
    print("[graph_analysis] Merging graph metrics with Isolation Forest scores...")
    provider_centrality = centrality[centrality["entity_type"] == "provider"].copy()
    provider_centrality = provider_centrality.rename(columns={"entity_id": "provider_id"})

    provider_flags = cluster_flags[cluster_flags["entity_type"] == "provider"].copy()
    provider_flags = provider_flags.rename(columns={"entity_id": "provider_id"})

    merged = if_scores.merge(provider_centrality, on="provider_id", how="left")
    merged = merged.merge(
        provider_flags[
            ["provider_id", "cluster_flag", "unique_members_30d", "super_biller_flag"]
        ],
        on="provider_id",
        how="left",
    )
    merged["cluster_flag"] = merged["cluster_flag"].fillna(0).astype(int)
    merged["super_biller_flag"] = merged["super_biller_flag"].fillna(0).astype(int)
    merged["degree_centrality"] = merged["degree_centrality"].fillna(0.0)
    merged["betweenness_centrality"] = merged["betweenness_centrality"].fillna(0.0)

    # Combined graph score: average of degree and betweenness centrality
    merged["graph_centrality_score"] = (
        merged["degree_centrality"] + merged["betweenness_centrality"]
    ) / 2.0

    print(f"[graph_analysis] Merged scores for {len(merged):,} providers.")
    return merged


def run_graph_analysis(
    claims_path: Path | None = None,
    if_scores_path: Path | None = None,
    centrality_output: Path | None = None,
    merged_output: Path | None = None,
) -> pd.DataFrame:
    """Run graph analysis pipeline and merge with IF scores."""
    root = get_project_root()
    if claims_path is None:
        claims_path = root / "data" / "processed" / "claims_clean.csv"
    if if_scores_path is None:
        if_scores_path = root / "data" / "processed" / "if_scores.csv"
    if centrality_output is None:
        centrality_output = root / "data" / "processed" / "graph_centrality.csv"
    if merged_output is None:
        merged_output = root / "data" / "processed" / "graph_merged_scores.csv"

    print("[graph_analysis] Starting graph analysis pipeline...")
    claims = pd.read_csv(claims_path, parse_dates=["claim_date"])
    if_scores = pd.read_csv(if_scores_path)

    graph = build_bipartite_graph(claims)
    centrality = compute_centrality(graph)
    cluster_flags = flag_suspicious_clusters(claims)
    merged = merge_graph_with_if(centrality, cluster_flags, if_scores)

    centrality_output.parent.mkdir(parents=True, exist_ok=True)
    centrality.to_csv(centrality_output, index=False)
    merged.to_csv(merged_output, index=False)

    print(f"[graph_analysis] Centrality saved to {centrality_output}")
    print(f"[graph_analysis] Merged scores saved to {merged_output}")
    print("[graph_analysis] Graph analysis complete.")
    return merged


if __name__ == "__main__":
    run_graph_analysis()
