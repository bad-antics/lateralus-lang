# Choosing between actions with Grugbot

Suppose a bot can either listen or reply, and you want replies to be about three times as frequent. The `weighted_select` function in `stdlib/grugbot/core.ltl` takes a list of action names paired with weights. It returns the name from one pair. Give listening a weight of 1 and replying a weight of 3.

```ltl
let actions = [["listen", 1], ["reply", 3]]
let next_action = grug_core.weighted_select(actions)
```

The weights add to 4. The function draws a number between 0 (inclusive) and 4 (exclusive), then subtracts each weight in list order. When the remainder reaches zero or below, it returns that action. A draw of 0.1 selects "listen". A draw of 2.5 passes the first action and selects "reply". Scaling both weights to 10 and 30 preserves their proportions.

## Run the example

From the repository root, build the modules and run the example with Python 3.10 or newer. These commands use a temporary directory in a POSIX shell. The core module imports the project's `hash` module, so compile that dependency alongside it. The name `grug_core` in the example comes from the output filename.

```sh
demo_dir=$(mktemp -d)
python3 -m lateralus_lang py stdlib/hash.ltl -o "$demo_dir/hash.py"
python3 -m lateralus_lang py stdlib/grugbot/core.ltl -o "$demo_dir/grug_core.py"
python3 -m lateralus_lang py examples/grugbot_weighted_actions.ltl -o "$demo_dir/example.py"
PYTHONPATH="$PWD" python3 "$demo_dir/example.py"
```

## Check the draws

The [example](../../examples/grugbot_weighted_actions.ltl) sets the Python backend's random seed to 42 immediately before drawing. For the weights above, these are the first eight results in order.

```text
['reply', 'listen', 'reply', 'listen', 'reply', 'reply', 'reply', 'listen']
```

Five of the eight draws are replies. The 3-to-1 weighting sets the chance on each draw. It does not schedule exactly three replies in every group of four. The example checks the full sequence so a change in the order of the actions or a random draw added before the loop is visible.

## Choose a fallback

Use nonnegative weights. If all weights are zero, the function returns the first action. For a bot that should pause when no action is enabled, place `["pause", 0]` first. An entirely empty list returns the empty string. The example checks both cases separately because a caller may want to log an empty configuration and treat "pause" as a normal outcome.
