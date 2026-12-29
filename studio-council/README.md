# studio-council

The four-model council layer for OpenMausBot. Each council bot's turn goes to a
local proxy that runs the five council stages across four Ollama Cloud models.

## Run it

Needs Python 3.10 or newer, and OpenMausBot's dependencies installed in the
folder above (`pnpm install`).

1. Put the four seat keys in `studio-council/.env` or export them:

   ```sh
   OLLAMA_KEY_DEEPSEEK=...
   OLLAMA_KEY_KIMI=...
   OLLAMA_KEY_MINIMAX=...
   OLLAMA_KEY_GLM=...
   ```

   With only one Ollama Cloud key, set `OLLAMA_API_KEY` and add
   `--shared-ollama-key` to `start`. A seat's own key always wins.

2. Add the council engine to `~/.openmausbot/config.json`, then restart OpenMausBot:

   ```sh
   cd studio-council
   bin/studio setup
   ```

   The previous file is kept as `config.json.before-studio`.

3. Create the thirteen council bots:

   ```sh
   bin/studio team --dry-run
   bin/studio team
   ```

4. Start the proxy, the daemon and Mission Control:

   ```sh
   bin/studio start
   ```

   It prints whether each service and OpenMausBot are healthy. Ctrl-C stops them.

5. Talk to any council bot in OpenMausBot, or queue a message from another terminal:

   ```sh
   bin/studio ask ceo "What should we build next?" --wait 1800
   ```

Mission Control is at http://127.0.0.1:8811 and the proxy at
http://127.0.0.1:8010/v1. `bin/studio status` checks them.

## Where things live

Everything the studio writes goes to `~/.studio-council` (or `--home DIR`):
`tracker.db`, queued messages, replies, the proxy key and `logs/`.
`logs/turns.jsonl` has one line per council turn.

Options go before the subcommand: `--home`, `--omb-dir`, `--omb-port`,
`--proxy-port`, `--mission-port`. `STUDIO_PLAN_SLOTS` sets how many cloud calls
run at once (default 3).

## Not included

The hands bots (`eng-exec`, `qa-exec`, `ops-exec`) need the macOS sandbox jail,
which is not built. Their engines stay disabled and `bin/studio team` leaves
them out.

## Tests

```sh
python3 -m pytest tests -q
```
