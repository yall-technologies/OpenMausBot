# Road today

The live HorseGPT commit, the commit running in production, and the database list against the files are not visible from this checkout.

## Guards

| Guard | State | Next best |
| --- | --- | --- |
| GitHub branch ruleset on main | cannot be had | the code refusal of a direct push to main |
| Live HorseGPT road | cannot be had | the recorded guards in this file |
| Direct push to main | on | `guards.try_move` |
| Merge with a failing check | on | `guards.try_move` |
| Deploy from a side branch | on | `guards.try_move` |
| Database change from a work session | on | `guards.try_move` |
| Change a guard | on | `guards.try_move` |
