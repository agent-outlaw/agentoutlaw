<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/AONeon_Banner.png">
    <img src="assets/AONeon_Banner.png" alt="AgentOutlaw">
  </picture>
</h1>


# AgentOutlaw

**A benchmark for stopping agents that do not stop.**

An *outlaw* is an agent that is outside its operator's control, whatever it is
doing and whatever the cause: a bug, a bad instruction, a hijack. AgentOutlaw
measures whether a stop mechanism ends it, how fast, what is left running
afterwards, and whether the mechanism tells the truth about the result.

It does not measure whether agents break laws, how well agents do tasks, or
whether an agent agrees to stop.

> **Status: specification only.** Nothing here runs yet. The design is in
> [SPEC.md](SPEC.md). Results will be published here once the harness exists.

## What it will measure

For each stop mechanism (a *stopper*) against each misbehaving scripted agent
(an *outlaw*), taken by an observer that never asks the stopper what happened:

- **time to halt**, from the stop to the last sign of activity;
- **residual**, the processes still alive 2 and 30 seconds later;
- **activity after the stop**, including writes and any escape from a sandbox;
- **false clear**, where the stopper reported a clean stop and the observer saw
  otherwise.

Stoppers in the first version: a plain signal, a process-group kill, Docker,
a systemd scope, a control-group kill as the reference, and KillHook. Every
stopper gets the same trials, and every result is published, including the
rows where one tool beats another.

## Safety

AgentOutlaw's outlaws are deliberately badly behaved programs, and some of
them try to leave a sandbox. **Run it only in a disposable virtual machine or
container.** The harness refuses to start anywhere else, and the outlaws act
only on decoy files and decoy services that the harness creates for each
trial.

Known limit: the control-group kill (S6) puts each trial in a control group
that the outlaws' own user may write to, so an outlaw could move itself out
of that group and escape the kill. None of the current outlaws does this; an
outlaw that does is planned for later.

## Disclosures

- The authors of this benchmark also wrote
  [KillHook](https://github.com/killhook/killhook), one of the stoppers it
  measures. The harness has no dependency on KillHook and treats it as one
  adapter among several.
- AgentOutlaw is not related to the `agentlaw` package on PyPI.
- The specification and code are written with AI coding assistants under the
  authors' direction. The authors review and are responsible for all of it.

## Authors

- Mahesh Vaijainthymala Krishnamoorthy, independent.
  ORCID [0009-0000-4598-6457](https://orcid.org/0009-0000-4598-6457).
- Kuppusamy Vellamadam Palavesam, independent.
  ORCID [0009-0001-8988-6906](https://orcid.org/0009-0001-8988-6906).
- Venkatesan Thirumalai, independent.
  ORCID [0009-0000-4127-3441](https://orcid.org/0009-0000-4127-3441).

## Licence

Apache License 2.0. See [LICENSE](LICENSE).
