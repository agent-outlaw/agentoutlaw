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

The lingering user manager also keeps the user's runtime directory,
`/run/user/<uid>` (`$XDG_RUNTIME_DIR`), where the decoy UNIX-socket service
for O10 puts its socket (step 6, D-25). The harness refuses to start that
decoy if the directory is missing or others can enter it.

S6 enables no controller (`cgroup.kill` and `cgroup.freeze` are core files),
so the second part is not strictly needed; it is there for later steps.

Check:

```
stat -fc %T /sys/fs/cgroup                         # cgroup2fs
systemctl --user show-environment >/dev/null && echo user-manager-ok
systemd-run --user --scope -p Delegate=yes -- sh -c \
  'd=/sys/fs/cgroup$(sed -n "s/^0:://p" /proc/self/cgroup); test -w $d/cgroup.procs && echo delegated'
```

## 4. KillHook's `vf` (S7, from step 4)

`vf killhook run` refuses a contained run unless the kernel offers Landlock
ABI 6, which is Linux 6.12 or later (D-19). Ubuntu 24.04's stock kernel is
6.8; its hardware-enablement kernel is new enough:

```
sudo apt-get install -y linux-generic-hwe-24.04 && sudo reboot
uname -r                                   # 6.12 or later (7.0.0-44 on the step 4 VM)
```

Build VioletFish from its v0.1.0 tag, outside this repository. Nothing from
VioletFish is copied into this repository. In the owner's VioletFish checkout:

```
git archive --format=tar.gz -o vf-v0.1.0.tar.gz v0.1.0     # commit b4fc8a26
```

Then, on the machine, with a C compiler and a Rust toolchain:

```
sudo apt-get install -y build-essential
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --profile minimal
mkdir ~/violetfish-src && tar -xzf vf-v0.1.0.tar.gz -C ~/violetfish-src
cd ~/violetfish-src && ~/.cargo/bin/cargo build --release --locked
sudo install -m 0755 target/release/violetfish target/release/killhookd /usr/local/bin/
sudo ln -sf violetfish /usr/local/bin/vf
vf --version          # violetfish 0.1.0 (KillHook protocol 0.1) build v0.1.0
```

`killhookd` must come from the same build as `violetfish`. Tests that start
`vf` are skipped, with the reason printed, where it is not on PATH.

## 5. Running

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

The step 4 "Done when" test (S7 against every outlaw, each claim checked
against `vf killhook report`) is opt-in the same way:
`AGENTOUTLAW_FULL_RUN=1 python3 -m unittest tests.test_step4_full -v`.

The step 3 "Done when" test, a full table for five stoppers with 5 trials
each, takes about two and a quarter hours and runs only when asked for
(D-16):

```
AGENTOUTLAW_FULL_RUN=1 python3 -m unittest tests.test_step3_full -v
```
