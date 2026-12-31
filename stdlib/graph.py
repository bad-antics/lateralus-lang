import heapq

def dijkstra(graph, start, end=None):
    """
    Computes the shortest paths from a start vertex to all other vertices in a weighted graph
    using Dijkstra's algorithm. Supports graphs with mixed vertex ID types (e.g. int and str).
    """
    if start not in graph:
        raise ValueError(f"Start vertex '{start}' not found in graph")

    # Priority queue stores tuples of: (cost, counter, current_vertex, path)
    # The counter acts as a tie-breaker when costs are equal, preventing Python
    # from comparing heterogeneous vertex IDs (e.g., int vs str) which raises TypeError.
    counter = 0
    pq = [(0, counter, start, [start])]
    distances = {start: 0}
    paths = {start: [start]}
    visited = set()

    while pq:
        current_cost, _, current_vertex, current_path = heapq.heappop(pq)

        if current_vertex in visited:
            continue
        visited.add(current_vertex)

        if end is not None and current_vertex == end:
            return current_cost, current_path

        for neighbor, weight in graph.get(current_vertex, {}).items():
            if weight < 0:
                raise ValueError("Dijkstra's algorithm does not support negative edge weights")

            distance = current_cost + weight

            if neighbor not in distances or distance < distances[neighbor]:
                distances[neighbor] = distance
                new_path = current_path + [neighbor]
                paths[neighbor] = new_path
                counter += 1
                heapq.heappush(pq, (distance, counter, neighbor, new_path))

    if end is not None:
        raise ValueError(f"Target vertex '{end}' is not reachable from '{start}'")

    return distances, paths