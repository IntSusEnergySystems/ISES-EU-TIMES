# The CÉCI clusters (nic5, nic6): ssh connections and polling

The CÉCI administrators asked twice (3 and 4 December 2026) that this project's agent make far fewer ssh
connections: the `gwceci.uliege.be` gateway's log showed a new connection about every minute, with bursts of four to
eight within a few seconds, from the agent's polling loops (each `studio status`, `squeue`, `rsync` or `scp` was a new
ssh connection, and every connection to nic5 or nic6 is a second one through the gateway, `ProxyJump gwceci`). These
rules apply to every person, script and agent that reaches the clusters from this project.

## 1. Every connection is multiplexed

`~/.ssh/config` has, in the `Host` sections of `gwceci`, `nic5` and `nic6` (and of any other CÉCI cluster used):

```
    ControlMaster auto
    ControlPath ~/.ssh/cm-%r@%h:%p
    ControlPersist 10m
```

The first ssh to a host opens a master connection; every later ssh, rsync or scp to it goes through that connection's
local socket (`~/.ssh/cm-squoilin@nic5.uliege.be:22`...) instead of opening a new one, and the master stays open 10
minutes after the last session closes. nic5's and nic6's masters reach the cluster through the gateway's master: a
single gateway connection for both. A repeated command also takes 0.2 s instead of 0.7-0.9 s.

Check it:

```bash
ssh -G nic6 | grep -i '^control'     # controlmaster auto, controlpath ..., controlpersist 600
ssh -O check nic6                    # "Master running (pid=...)" once a first connection was made
ls ~/.ssh/cm-*                       # the masters' sockets
```

The scripts refuse to reach a cluster without it: `require_mux <host>` (`backends/lib.sh`) stops the studio's
cluster backend (`backends/nic6.sh`, used for nic5 and nic6) and the regeneration scripts
(`datapipe/veda/slurm/v5_full.sh`, `after_full.sh`) with an explanation when `ssh -G <host>` does not show
`controlmaster auto`.

## 2. Poll rarely, and once per job

Multiplexing removes the new connections; the polling still runs commands on the login nodes. So:

- a running job is polled at most every 5 minutes (`datapipe/veda/fast_debug.sh`: `studio status` every 300 s), a long
  job (xl2times, 40-60 min; a full solve, 20-40 min) at most every 10 minutes (`v5_full.sh`, `after_full.sh`: 600 s);
- one loop per job: never several watchers polling the same run, nor a watcher per copy of a run polling every minute
  (the races of a solve on nic5 and nic6 poll both copies every 5 minutes at most, in one loop, until one starts, then
  only the winner);
- a check by hand or by the agent's heartbeat (every 30 minutes: one `squeue` per cluster) is enough between them; a
  completion is better learned once, at the end, than by fast polling;
- several commands for one cluster go in one ssh (`ssh nic6 'squeue ...; sacct ...'`), not one ssh each;
- prefer Slurm's own waiting where it fits (`sbatch --wait`, a dependency `--dependency=afterany:<job>`) to a loop.

## 3. What changed on 4 December 2026

- `~/.ssh/config`: the three lines above in `gwceci`, `nic5` and `nic6` (backup `~/.ssh/config.bak-2026-12-04`);
- `backends/lib.sh`: `require_mux`; `backends/nic6.sh`, `datapipe/veda/slurm/v5_full.sh` and `after_full.sh` call it;
- polling intervals: `v5_full.sh` and `after_full.sh` 60 s -> 600 s, `fast_debug.sh` 60 s -> 300 s; the agent's ad-hoc
  watchers (race of two copies, fetch after the end) poll every 300 s or more;
- documented here, in README section 5 ("Clusters and ssh"), docs/data/phase1.md section 104, docs/data/progress.md,
  and the environment notes `~/llm/env-nic6-ceci.md` and `~/llm/env-nic5-ceci.md`.
