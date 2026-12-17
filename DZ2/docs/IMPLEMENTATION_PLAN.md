# SlipPy — Implementation Plan

**Assignment:** Intelligent Systems, ETF Belgrade, 2026/27, Project 2  
**Source:** `IS_DZ2_2026.pdf`  
**Target:** `DZ2/core/agents.py`  
**Status:** implementation and verification pending

## 1. Goal and scope

Implement the four search agents required by the assignment:

- `MaxNAgent` for two to four rational players;
- `MinimaxAgent` for two rational players;
- `MinimaxAlphaBetaAgent` for two rational players;
- `NegascoutAgent` for two rational players.

The existing `RandomAgent`, command-line interface, graphical interface, map parser,
movement rules and state representation are supplied code. Production changes should
be limited to `core/agents.py`. Do not reimplement movement, present collection or
rendering, and do not add third-party dependencies.

The public interface remains:

```python
def choose_action(self, grid: Grid, state: State, depth: int) -> str | None:
```

Return one legal action. Return `None` for a terminal state and `PASS` when the
current player has no legal movement.

## 2. State and game interfaces

Use the supplied immutable `State` fields:

- `players`: tuple of bit masks, one position per player;
- `presents`: mask of remaining presents;
- `scores`: tuple of current scores;
- `current_player`: index of the player whose turn it is;
- `remaining_turns`: remaining individual turns, or `None` when unlimited;
- `consecutive_passes`: number of consecutive passes.

Use `Grid` as the single source of game rules:

| Interface | Use |
|---|---|
| `grid.get_successors(state)` | Ordered `(action, successor)` children |
| `grid.move(state, action)` | Apply one legal action |
| `grid.is_terminal(state)` | Terminal-state test |
| `grid.winners(state)` | Winners at a terminal state |
| `grid.legal_actions(state)` | Legal actions and `PASS` |

The successor order is significant and must be preserved:
`UP`, `STEP_UP`, `RIGHT`, `STEP_RIGHT`, `DOWN`, `STEP_DOWN`, `LEFT`,
`STEP_LEFT`. On equal evaluation values, choose the first action in this order.

## 3. Common search conventions

Each call to `choose_action` must use only local search data so repeated calls do
not reuse stale results. The root is the current state and the requested `depth`
counts individual player turns (plies), including the selected root action.

At a node, evaluate immediately when either condition holds:

1. `grid.is_terminal(state)` is true; or
2. the depth limit has been reached.

Otherwise expand `grid.get_successors(state)`. A child is searched with depth minus
one. A legal action must always be returned when the root is non-terminal; the
supplied grid returns `PASS` if movement is impossible.

Use deterministic traversal in the order returned by `get_successors`. Do not sort
equal actions or introduce random tie-breaking.

For a terminal state, the natural game result is available from `grid.winners`.
For a depth-limited state, use a heuristic based on the current score and remaining
present values. A simple compatible baseline is:

```text
evaluation(player) = score[player]
                  + sum(value of every remaining present)
```

This represents the optimistic upper bound available to every player. If a more
informative heuristic is added, keep it deterministic, explain it in the defense,
and use it consistently for all required agents.

## 4. MaxN

MaxN is the multi-player algorithm. A leaf evaluation is a tuple with one value per
player, for example the current scores plus the heuristic value for remaining
presents. At an internal node, the player whose turn it is selects the child whose
tuple component for that player is greatest. Return the selected action at the root.

Important details:

1. Preserve the complete utility tuple through recursion.
2. Select using `state.current_player`, not the root player.
3. Keep the first child on equal values to satisfy the required tie order.
4. Cache only if the cache key includes all state fields and remaining depth.

MaxN is the only required algorithm that naturally supports three or four players.

## 5. Minimax

Minimax is restricted to two players. At a leaf, calculate the utility from the
current root player's perspective:

```text
utility = evaluation(root_player) - evaluation(opponent)
```

At a maximizing node (`state.current_player == root_player`), choose the greatest
child utility. At an opponent node, choose the smallest utility. Preserve the first
child on equality. The root action is the action associated with the best child;
the recursive function may return both `(value, action)` or just a value below the
root.

The implementation should reject or avoid using this agent for maps with more than
two players, matching the validation already present in `main.py`.

## 6. Minimax with alpha-beta pruning

Implement the same two-player utility and maximizing/minimizing decisions as
Minimax, adding the usual bounds:

- `alpha`: best value already guaranteed to the maximizing player;
- `beta`: best value already guaranteed to the minimizing player.

After each child, update the relevant bound. Stop expanding a node when
`alpha >= beta`. Child order must remain unchanged because it determines both
tie-breaking and pruning behavior. Alpha-beta must return the same selected action
and value as the unpruned Minimax for the same state, depth and successor order.

Do not prune on equality before applying the bound update if that would alter the
first-action tie policy; use one clearly documented convention and test it against
Minimax.

## 7. Negascout

Implement NegaScout (principal-variation search) for the two-player zero-sum utility.
Use the standard null-window search for siblings after the first child:

1. Search the first child with the full window.
2. Search each later child with a narrow window around the current best value.
3. If the narrow search shows that the child may be better but does not establish
   its exact value, re-search it with the full window.
4. Update the best value and window, preserving the first action on ties.

The sign of the returned value must change when the perspective changes. Ensure
the implementation handles terminal and depth-limit leaves consistently with
Minimax. Verify that NegaScout returns the same action as Minimax on all supplied
maps for the same depth; the number of visited nodes may differ.

## 8. Verification plan

Run syntax checks first:

```bash
cd DZ2
python3 -m py_compile main.py game.py core/*.py gui/*.py
```

Then exercise the supplied maps with a finite round limit:

```bash
python3 main.py maps/map0.txt MaxN MaxN --depth 4 --rounds 20 --headless
python3 main.py maps/map0.txt Minimax Minimax --depth 4 --rounds 20 --headless
python3 main.py maps/map0.txt MinimaxAlphaBeta MinimaxAlphaBeta --depth 4 --rounds 20 --headless
python3 main.py maps/map0.txt Negascout Negascout --depth 4 --rounds 20 --headless
```

Repeat with `map1.txt` and `four-player-map.txt`. For three/four players use MaxN;
for two players compare all four algorithms where applicable. Record the actual
winner, scores and whether the run terminates.

Acceptance checks:

- terminal root returns `None`;
- a non-terminal root with no movement returns `PASS`;
- all returned actions are legal;
- depth 1 evaluates immediate successors only;
- equal children select the first successor;
- MinimaxAlphaBeta and Negascout agree with Minimax on selected actions;
- MaxN runs correctly with two, three and four players;
- finite `--rounds` prevents unbounded games;
- no unfinished `NotImplementedError` remains in the four concrete agents.

If Pygame is installed, perform a graphical smoke test. If it is unavailable,
report that only headless and syntax checks were performed.

## 9. Defense notes

Be prepared to explain the difference between a state and an action, why depth is
measured in individual turns, how the current player selects a child, why MaxN uses
a utility vector while Minimax uses a scalar difference, and how alpha-beta and
NegaScout reduce work without changing the result. Also explain the first-successor
tie rule and why an unlimited game can continue forever when presents are
inaccessible or players keep moving.
