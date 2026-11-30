# Tutorial: Edsger Dijkstra's Shortest Path Algorithm & Edge Relaxation in Lateralus

> **Bounty Claim:** `stdlib/dijkstra.ltl` — Edsger W. Dijkstra's 1956 Single-Source Shortest Path (SSSP) algorithm, edge relaxation invariants, greedy frontier expansion, and route reconstruction.

---

## 1. Theoretical Analysis & Mathematical Foundations

Edsger W. Dijkstra’s 1956 single-source shortest path (SSSP) algorithm remains a cornerstone of graph theory and network routing protocols (such as OSPF and IS-IS). Given a weighted directed graph $G = (V, E)$ with non-negative edge weights $w: E \to \mathbb{R}_{\ge 0}$ and a designated source vertex $s \in V$, Dijkstra's algorithm computes the shortest path distances $d[v]$ from $s$ to all other reachable vertices $v \in V$.

### 1.1 The Greedy Choice Property
Dijkstra's algorithm is a quintessential greedy algorithm. At each step, it selects the unvisited vertex $u$ with the minimum tentative distance $d[u]$:
$$u = \arg\min_{v \in V \setminus S} d[v]$$
where $S$ is the set of vertices whose shortest paths have already been finalized. The greedy choice property guarantees that once a vertex $u$ is extracted from the min-priority frontier and added to $S$, its tentative distance $d[u]$ is precisely and irrevocably its true shortest path distance from $s$. This relies strictly on the invariant that all edge weights are non-negative ($w(u, v) \ge 0$), preventing any subsequent path from discovering a shorter detour.

### 1.2 Edge Relaxation and the Triangle Inequality
For any directed edge $(u, v)$ with weight $w(u, v)$, if we know the shortest path distance to $u$ is $d[u]$, we can attempt to improve the tentative distance to $v$ via the **relaxation** step:
$$\text{if } d[u] + w(u, v) < d[v] \text{ then } d[v] \leftarrow d[u] + w(u, v)$$
This operation enforces the fundamental **triangle inequality** in metric spaces: the shortest distance to $v$ cannot exceed the shortest distance to an intermediate neighbor $u$ plus the direct cost of traversing $(u, v)$.

### 1.3 Optimal Substructure
Shortest paths exhibit optimal substructure: if $P = \langle v_0, v_1, \dots, v_k \rangle$ is a shortest path from $v_0$ to $v_k$, then any subpath $\langle v_i, \dots, v_j \rangle$ ($0 \le i \le j \le k$) is likewise a shortest path between $v_i$ and $v_j$. This recursive formulation allows dynamic programming and greedy frontier expansion to converge globally.

---

## 2. Runnable Pipeline: Autonomous ISP Routing Simulation

Below is the complete, runnable implementation of Dijkstra's SSSP algorithm in Lateralus (`examples/dijkstra_tutorial.ltl`). It simulates autonomous ISP packet routing across multi-hop router topologies with latency metrics and backward path reconstruction.

```lateralus
// ============================================================================
// Edsger Dijkstra's Shortest Path Algorithm in Lateralus
// Demonstrating edge relaxation, greedy frontier expansion, and route reconstruction.
// ============================================================================

// Represents a weighted directed graph edge (router link)
struct Edge {
    u: int,
    v: int,
    weight: int
}

// Represents a network routing result
struct RouteResult {
    distances: list<int>,
    predecessors: list<int>,
    reachable_count: int
}

// Compute single-source shortest paths using Dijkstra's algorithm
fn dijkstra(num_vertices: int, edges: list<Edge>, source: int) -> RouteResult {
    let INF = 999999999;
    
    // Initialize distance array and predecessor array
    let mut dist = list_repeat(num_vertices, INF);
    let mut pred = list_repeat(num_vertices, -1);
    let mut visited = list_repeat(num_vertices, 0);
    
    dist[source] = 0;
    let mut reachable = 0;

    let mut i = 0;
    while i < num_vertices {
        // Find unvisited vertex with minimum tentative distance
        let mut u = -1;
        let mut min_dist = INF;
        
        let mut j = 0;
        while j < num_vertices {
            if visited[j] == 0 and dist[j] < min_dist {
                min_dist = dist[j];
                u = j;
            }
            j = j + 1;
        }

        // If no reachable unvisited vertex remains, break
        if u == -1 or min_dist == INF {
            break;
        }

        visited[u] = 1;
        reachable = reachable + 1;

        // Relax all outgoing edges from u
        let mut e_idx = 0;
        while e_idx < list_length(edges) {
            let edge = edges[e_idx];
            if edge.u == u {
                let v = edge.v;
                let w = edge.weight;
                if visited[v] == 0 and dist[u] + w < dist[v] {
                    dist[v] = dist[u] + w;
                    pred[v] = u;
                }
            }
            e_idx = e_idx + 1;
        }

        i = i + 1;
    }

    return RouteResult {
        distances: dist,
        predecessors: pred,
        reachable_count: reachable
    };
}

// Reconstruct path from source to target using predecessor pointers
fn reconstruct_path(pred: list<int>, target: int) -> list<int> {
    let mut path = [];
    let mut curr = target;
    while curr != -1 {
        path = list_prepend(path, curr);
        curr = pred[curr];
    }
    return path;
}

@test
fn test_dijkstra_isp_topology() {
    // ISP Topology with 5 routers (0 to 4)
    // 0 -> 1 (cost 4), 0 -> 2 (cost 2)
    // 1 -> 2 (cost 1), 1 -> 3 (cost 5)
    // 2 -> 3 (cost 8), 2 -> 4 (cost 10)
    // 3 -> 4 (cost 2)
    let edges = [
        Edge { u: 0, v: 1, weight: 4 },
        Edge { u: 0, v: 2, weight: 2 },
        Edge { u: 1, v: 2, weight: 1 },
        Edge { u: 1, v: 3, weight: 5 },
        Edge { u: 2, v: 3, weight: 8 },
        Edge { u: 2, v: 4, weight: 10 },
        Edge { u: 3, v: 4, weight: 2 }
    ];

    let result = dijkstra(5, edges, 0);
    
    // Verify shortest distances from router 0
    // 0 -> 0: 0
    // 0 -> 1: 4 (0 -> 1)
    // 0 -> 2: 2 (0 -> 2)
    // 0 -> 3: 9 (0 -> 1 -> 3, cost 4+5=9, or 0 -> 2 -> 1 -> 3)
    // 0 -> 4: 11 (0 -> 1 -> 3 -> 4, cost 4+5+2=11)
    assert(result.distances[0] == 0);
    assert(result.distances[1] == 4);
    assert(result.distances[2] == 2);
    assert(result.distances[3] == 9);
    assert(result.distances[4] == 11);

    // Verify path reconstruction to router 4
    let path = reconstruct_path(result.predecessors, 4);
    assert(list_length(path) == 4); // [0, 1, 3, 4]
}