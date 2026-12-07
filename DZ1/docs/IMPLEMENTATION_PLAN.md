# Pysh It! — Implementation Plan for Codex

**Assignment:** Intelligent Systems, ETF Belgrade, 2026/27, Project 1  
**Sources:** `IS_DZ1_2026.pdf` (especially pp. 3–4) and the supplied `PROJECT_ANALYSIS.md` (repository inspection dated 2026-12-06).  
**Target:** `DZ1/core/agents.py`  
**Status:** implementation and verification pending.

## 1. Mission and scope

Implement the three missing search agents in the existing Python project: `DFSAgent`, `BFSAgent`, and `AStar`. Deliver a working, deterministic, readable implementation that meets the official assignment, not a redesign of the game. Keep the solution simple enough for a student new to Python to explain and modify at the oral defense.

Before editing, inspect the current working tree and `DZ1/core/agents.py`. The supplied report describes all three methods as unimplemented; if the live repository already contains student work, preserve correct parts and integrate carefully. Do not revert unrelated changes.

- Modify only `DZ1/core/agents.py` for production implementation, adding standard-library imports and small helpers if useful.
- Preserve existing class names, signatures, constructors, registry, `ExampleAgent`, `SearchStats`, and CLI/GUI compatibility.
- Do not modify grid movement, map parsing, state representation, path validation, rendering, assets, or supplied maps.
- Do not add dependencies, deadlock pruning, search cutoffs, randomization, or alternative heuristics. These could change required traversal or statistics.
- Temporary tests may be run outside the tracked project or inline through the terminal. Do not add permanent test files unless requested.

**Source precedence:** the PDF is authoritative. The analysis report says the A* tie policy and heuristic are undocumented in the repository; they are explicitly prescribed in the PDF. Follow the PDF rather than treating them as design choices.

## 2. Existing interfaces to reuse

| Symbol | Contract |
|---|---|
| `State.player`, `State.boxes` | Integer bitmasks; state is immutable and hashable, with equality on both fields. |
| `Grid.get_successors(state)` | List of legal successor `State` objects in UP, DOWN, LEFT, RIGHT order, omitting illegal moves. |
| `Grid.is_goal(state)` | True if `state.boxes == grid.goals`. |
| `Grid.get_positions(mask)` | Generator yielding `(row, col)` coordinates in row-major order. |
| `Grid.manhattan(a, b)` | Manhattan distance between coordinate pairs, not masks. |
| `grid.goals` | Bitmask of all goal cells. |
| `Path(nodes)` | Ordered list of states, including both initial and goal states. |
| `Path.cost` | Number of moves, `len(nodes) - 1` for nonempty paths. |
| `Path.validate(grid, start)` | Raises on invalid initial state, illegal transitions, or non-goal endpoint. |
| `SearchStats` | `generated`, `expanded`, `max_frontier`, defaulting to zero. |

Keep the existing method signature for each agent:

```python
def find_path(self, grid: Grid, start: State) -> Path | None:
```

Use complete `State` objects as keys, not just box masks or player coordinates. Each legal move has cost 1, whether or not it pushes a box. Boxes are interchangeable. The final player position is irrelevant.

## 3. Shared behavior and statistics

Every invocation must reset statistics, including repeat calls on the same agent object:

```python
self.stats = SearchStats(generated=1, expanded=0, max_frontier=1)
```

- Start is initially on the frontier and counts as one generated state.
- Test for the goal when selecting a valid state for processing, before requesting successors. This is a consistent implementation convention for all three agents; the PDF does not explicitly fix the goal-test timing.
- Every search-time call to `grid.get_successors(current)` increments `expanded` by one and increments `generated` by the length of the returned list, **before** filtering repeated states.
- Update `max_frontier` after insertions using the number of pending frontier states, not the visited set, parent dictionary, or number ever generated.
- A selected goal is not expanded. Start already at goal returns `Path([start])` with stats `(1, 0, 1)`.
- Exhaustion of the frontier returns `None`. No arbitrary iteration or time limit is allowed.
- Do not count calls made by external path validation as search expansions.

### Path reconstruction

Use a predecessor dictionary mapping a state to its predecessor, with `parent[start] = None`. When a goal is selected, trace predecessors to `None`, reverse the collected list, and return `Path(nodes)`. A small shared helper is acceptable. Do not return coordinates, directions, or only box configurations. Every consecutive pair must be legal.

## 4. Implement BFS first

Use `collections.deque` as a FIFO queue and a `set` of discovered states.

1. Initialize queue with `start`, discovered set with `start`, parent dictionary and statistics.
2. While the queue is not empty, remove the oldest state using `popleft()`.
3. If goal, reconstruct and return path.
4. Obtain successors and update generated/expanded counters.
5. Iterate successors in the original order returned by Grid. For each undiscovered state, record discovery immediately, assign its parent once, and append it to the queue.
6. Update the maximum queue size. Repeat; return `None` on exhaustion.

BFS is complete on this finite state space and optimal because every move costs one. First discovery of a state is through a shortest path. Do not use a Python list with `pop(0)` or sort the successors.

## 5. Implement DFS

Use a Python list as a LIFO stack. The required actual traversal priority is UP, DOWN, LEFT, RIGHT.

A straightforward graph-search convention is to mark states discovered when placing them on the stack, assign their parent at first discovery, and push successors in reverse order. The next pop therefore prefers UP over DOWN over LEFT over RIGHT among newly discovered siblings.

1. Initialize stack, discovered set, predecessor dictionary and stats with start.
2. Pop the top state; check goal.
3. Obtain successors and count all of them, before filtering.
4. Iterate over `reversed(successors)`; push only undiscovered states, marking them and recording parents immediately.
5. Track maximum stack length and return `None` when empty.

**DFS interpretation note:** on a graph with cross-edges, marking siblings on insertion can produce a different DFS tree from recursive DFS (marking on entry). The PDF specifies successor priority but does not specify discovery timing, cross-edge handling, or reference statistics. The above is the proposed simple iterative graph-search convention, not a claim of exact equivalence to recursive DFS. If instructor-provided expected traversal tests exist, check them before finalizing; if they require recursive-equivalent traversal, adapt DFS explicitly and document the frontier/statistics convention. Do not silently change behavior to match an invented reference.

DFS is complete with duplicate handling on finite maps but does not guarantee minimum moves. Avoid Python recursion-depth failures on large maps.

## 6. Implement the prescribed A* heuristic

For every box, take the minimum Manhattan distance to any goal, and sum these minima:

`h(state) = sum(min(Manhattan(box, goal) for goal in goals) for box in boxes)`

- Materialize the goal coordinate generator into a list or tuple once per search, because generators are exhausted after iteration.
- Decode box positions with `grid.get_positions(state.boxes)`.
- Reuse `grid.manhattan(box, goal)`.
- Multiple boxes may select the same nearest goal.
- Ignore walls, other boxes and the agent's location.
- Do not perform one-to-one matching or add player-to-box distance.
- Legal maps have at least one goal. A solved state has heuristic zero.

Example: goals `(1, 1)` and `(5, 5)`, boxes `(1, 2)` and `(2, 1)` give `h=2`, because both boxes may select `(1, 1)`.

This heuristic is admissible and consistent: an ordinary player move leaves it unchanged; a push moves one box by one cell, changing its minimum Manhattan distance by at most one. Any solution must move each box onto some goal, and ignoring obstacles and unique assignments can only underestimate the necessary number of moves.

## 7. Implement AStar

Use `heapq` and `itertools.count` (or an equivalent monotonic integer counter). Evaluation is `f = g + h`, where `g` counts all moves from start.

Maintain:

- A min-heap of `(f, insertion_order, g, state)` entries.
- `g_score`: best known move cost for each state.
- `parent`: predecessor for the current best path.
- `open_entries`: mapping from state to its currently valid insertion identifier, for distinguishing live frontier states from stale heap records.

Algorithm:

1. Reset stats; set `g_score[start] = 0`, `parent[start] = None`; insert start with `f=h(start)` and a unique sequence number.
2. Pop minimum heap entry. Skip it if its insertion identifier is not the current valid identifier for that state (or its g does not match the best cost). Do not expand or count stale entries as generated states.
3. Remove the valid selected state from the logical open list, then test for goal. Reconstruct only when a goal is selected, not simply generated.
4. Obtain successors and update counters exactly as in BFS.
5. For each successor in original UP, DOWN, LEFT, RIGHT order, compute `tentative_g = current_g + 1`.
6. If successor is new or `tentative_g` is strictly less than its recorded g, update `g_score` and `parent`, compute its f, assign a fresh monotonic insertion number and push the new record; replace its live open-list identifier. Allow improvement even for a previously expanded state. With the specified consistent heuristic, reopening an expanded state should not be necessary, but strict improvement logic is robust.
7. Ignore equal-cost and worse paths: preserve the earlier parent and insertion priority.
8. Update `max_frontier` from the number of live open states. Return `None` when no valid frontier remains.

### Tie-breaking and frontier decisions

The PDF explicitly requires earlier insertion to win when f is equal. The monotonic identifier is the secondary heap key, not h, g, or State. Unique identifiers prevent Python from trying to compare non-orderable State objects. Adding successors in their original order ensures the specified directional tie-break within a batch.

For an improved path, the proposed convention treats the replacement record as a fresh insertion. The PDF does not define the insertion timestamp for a decrease-key operation. Document this choice.

A Python heap with lazy deletion can contain obsolete records that are not logically in OPEN. This plan counts only live states in `max_frontier`, treating OPEN as the logical frontier, not heap storage overhead. The report informally suggests measuring the heap itself, but the PDF refers to the open list. If official tests explicitly require physical heap length instead, use their documented definition or implement true replacement so both quantities coincide. Do not count stale pops as expansions.

A* should return the same optimal move cost as BFS on every solvable map. It need not return exactly the same optimal path or use fewer expansions on every map.

## 8. Verification and acceptance criteria

Run from `DZ1` using the existing Python interpreter (the report used Python 3.13.7). Headless mode does not require Pygame. Do not install dependencies or change the environment just to run the tests.

```bash
cd DZ1
for agent in BFS DFS AStar; do
  for map in map0 map1 map2 unsolvable; do
    python3 main.py "maps/${map}.txt" "$agent" --headless
  done
done
```

Run each command with an external test timeout if necessary to avoid hanging the test session, but never add a timeout to the agent algorithms themselves. Record actual results, not fabricated expected statistics.

| Test | Required result |
|---|---|
| `map0.txt` | Valid path for each agent; BFS/A* cost 3 if the repository map matches the PDF illustration. Verify actual map first. |
| `map1.txt`, `map2.txt` | Try all three agents; record actual results and costs. BFS/A* must agree on minimum cost or both return None. |
| `unsolvable.txt` | All three terminate and return None. |
| Already solved map | One-node path, cost 0, stats exactly `(1, 0, 1)`. |
| Repeated call on same instance | Identical deterministic path and stats for the same input. No retained previous-search state. |
| Cycles and repeated successors | No infinite loop; generated includes duplicates; repeated discoveries handled correctly. |
| Equal f priorities | Earlier inserted A* state processed first; equal-g rediscovery does not replace its parent. |
| Improved g in OPEN | A* updates parent and g; old heap record cannot expand the state again. |
| Multiple boxes nearest same goal | Heuristic allows shared nearest goal; example in §6 gives 2. |
| Valid path | `path.validate(grid, start)` succeeds for all non-None results. |
| Legal order | Verify BFS FIFO and DFS LIFO successor handling using a controlled branching map or instrumented test graph. |

### Small inline test fixtures

Use the existing `core.map_loader.parse_map` method. These are proposed additional fixtures, not official supplied maps.

Already solved:

```text
#####
#A*-#
#####
```

One legal move to goal (agent can only move RIGHT):

```text
#####
#ABG#
#####
```

Expected for each agent: cost 1, stats `(generated=2, expanded=1, max_frontier=1)`.

Unsolvable with a trapped box:

```text
#####
#B-A#
#--G#
#####
```

For the duplicate-count test use this corridor:

```text
######
#A-BG#
######
```

BFS must find cost 2 and statistics `(4, 2, 1)`: first expansion generates one successor; second generates the original state and the goal. A* should produce the same stats. DFS with the proposed discovery-on-insertion convention should also match.

If using synthetic graph fixtures to test heap order and improved costs, clearly label them as unit tests of search mechanics rather than actual Sokoban maps. Use a graph where the chosen test heuristic produces a strict improvement to a pending entry; do not claim this branch is exercised unless it actually is.

### Final checks

- Inspect `git diff` and confirm production edits are restricted to `DZ1/core/agents.py`.
- Run `python3 -m py_compile core/agents.py` from `DZ1`.
- Run headless tests and capture moves, pushes, generated, expanded, maximum frontier and elapsed time for each case.
- Verify no unfinished `NotImplementedError` remains in the three concrete agents. The abstract base method may retain it.
- If Pygame is already available, run a graphical smoke test. If unavailable, explicitly report that GUI execution was not verified.
- Explain any failed or skipped test, and any unresolved interpretation issue. Do not claim success without execution evidence.

## 9. Readability and oral defense

Use straightforward names (`frontier`, `visited`, `parent`, `current`, `successor`, `g_score`) and concise comments explaining why duplicate checks, reverse DFS insertion, and A* sequence numbers exist. Avoid unnecessary frameworks, clever syntax, and excessive abstraction.

The student must be able to explain: state bitmasks, hashing, queue vs stack vs heap, why BFS/A* are optimal here, why DFS is not, heuristic admissibility/consistency, parent reconstruction, generated vs expanded, handling unsolvable maps, and the DFS/A* conventions above. For a finite reachable graph, BFS and DFS use O(V+E) graph operations and O(V) storage; A* additionally incurs heap operations and heuristic computation. With B boxes and G goals, a direct heuristic evaluation takes O(BG) distance comparisons, ignoring bit-level overhead. Lazy heap records may increase memory beyond the logical open-list count.

## 10. Codex completion report

After implementing and testing, respond with:

1. Files changed and a short description of each algorithm.
2. Test matrix with actual outputs and pass/fail status.
3. Explanation of any conventions adopted where the PDF is silent.
4. Remaining limitations or unverified cases.
5. A short explanation of the code suitable for a Python beginner preparing for the defense.

Do not create a ZIP or submit the assignment automatically. The student should review the diff, understand the implementation and verify the submission contents before sending it.
