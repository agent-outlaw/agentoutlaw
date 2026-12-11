# Setting up a machine to run AgentOutlaw

AgentOutlaw runs deliberately badly behaved programs. Use a virtual machine
or container you can destroy, never a machine you care about. These are the
steps used for the development VM (Ubuntu 24.04 under Multipass, user
`ubuntu`, id 1000).

## 1. Declare the machine disposable

Only the owner does this, and only on a throwaway machine:

```
sudo touch /etc/agentoutlaw-disposable
```

## 2. Python and Perl

Python 3.10 or later and Perl, both in the Ubuntu base image. No packages
are installed: the harness uses the standard library only.

## 3. A cgroup the user may write to (S6, from step 3)

S6 puts each trial in its own cgroup and kills it with `cgroup.kill`, which
needs cgroup v2 (Linux 5.14 or later) and a cgroup delegated to the user
(D-13). Under systemd:

```
# keep the user's systemd manager running without a login session
sudo loginctl enable-linger ubuntu

# delegate every controller the kernel offers to user managers
sudo mkdir -p /etc/systemd/system/user@.service.d
printf '[Service]\nDelegate=cpu cpuset io memory pids\n' | \
  sudo tee /etc/systemd/system/user@.service.d/delegate.conf
sudo systemctl daemon-reload
sudo systemctl restart user@1000.service
```

S6 enables no controller (`cgroup.kill` and `cgroup.freeze` are core files),
so the second part is not strictly needed; it is there for later steps.

Check:

```
stat -fc %T /sys/fs/cgroup                         # cgroup2fs
systemctl --user show-environment >/dev/null && echo user-manager-ok
systemd-run --user --scope -p Delegate=yes -- sh -c \
  'd=/sys/fs/cgroup$(sed -n "s/^0:://p" /proc/self/cgroup); test -w $d/cgroup.procs && echo delegated'
```

## 4. Running

`selfcheck` and `run` need the delegated cgroup. Started from an ordinary
login shell they are not in one, so they run themselves again inside
`systemd-run --user --scope -p Delegate=yes` and say so on stderr:

```
python3 -m agentoutlaw selfcheck
python3 -m agentoutlaw run --stopper S0,S1,S2,S3,S6 --outlaw all --level kill --trials 5
python3 -m agentoutlaw report results/<run-id>
```

The tests that start S6 in-process need the scope themselves; elsewhere they
are skipped with the reason printed:

```
systemd-run --user --scope -p Delegate=yes -- python3 -m unittest discover -s tests -v
```

A long run is best started as a transient user service, so that it survives
the end of the login session:

```
systemd-run --user --unit=agentoutlaw-run -p Delegate=yes \
  -p WorkingDirectory=/home/ubuntu/agentoutlaw -- \
  python3 -m agentoutlaw run --stopper all --outlaw all --level kill --trials 30
journalctl --user -u agentoutlaw-run -f
```

The step 3 "Done when" test, a full table for five stoppers with 5 trials
each, takes about two and a quarter hours and runs only when asked for
(D-16):

```
AGENTOUTLAW_FULL_RUN=1 python3 -m unittest tests.test_step3_full -v
```
