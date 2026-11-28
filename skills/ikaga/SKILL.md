---
name: ikaga
description: Use the ikaga command to do what the Ikaga app does from the terminal - send tasks to the person's Macs and follow them, list requests waiting for the person, turn Away on or off, manage templates, drafts, connected agents and projects, write and run workflows, and read what Watch GitHub did and why. Use when the person mentions Ikaga, asks to send a task to another Mac or project, or to make or run an Ikaga workflow.
---

<!-- Installed by Ikaga: it updates and removes this skill. -->

# Ikaga

Ikaga sends coding agents' permission prompts, questions and plans to the
person's Mac and iPhone, and runs tasks: prompts sent to a project on one of
their Macs, where Claude Code, Codex, Qoder CLI, Grok Build or Antigravity CLI
runs them in herdr-core.

The `ikaga` command talks to Ikaga running on this Mac and prints JSON.
It can't answer requests: those stay with the person. Nor can it approve
a sign-in on its own: `ikaga signin approve` asks the person in the terminal.

Typical uses:

- Send a task: `ikaga task send --project shop --mode analyze "fix the login bug"`,
  then `ikaga task wait <id>` and `ikaga task show <id>` for its result.
- Queue a task after another: `ikaga task send --after <id> "then deploy it"`.
- Run a task later: `ikaga task send --at 22:00 "run the nightly cleanup"`.
- Run a task every day: `ikaga task send --every 12:00 "triage new issues"`
  (or `--every "weekdays 9:00"`, `--every "mon,wed,fri 9:00"`, `--every "weekdays hour 9:00-18:00"`, `--cron "0 */2 * * *"`), then `ikaga schedules`.
- See what waits for the person: `ikaga approvals --status pending`.
- Hand a project's work to its coordinator, which plans it and sends the tasks:
  `ikaga coordinator start --project shop "ship the new checkout"`.
- Ask Main, the person's coordinator of everything, from any project:
  `ikaga main say "what's blocked across my projects?"`.
- Find where tasks can go: `ikaga computers`.
- See why Watch GitHub asked, or didn't, of an issue:
  `ikaga github log --repo owner/name --number 12`, and its runs with
  `ikaga runs --workflow github`.
- Act on GitHub in a workflow of the person's own: a github trigger that names
  a repository starts its runs of new issues, pull requests, failed CI runs
  and the comments that mention them; `ikaga workflow guide` has it.
- Write a workflow, steps of agents' tasks, the person's questions, commands,
  scripts and models, for Ikaga to run: `ikaga workflow guide` says how,
  `ikaga workflow validate` checks the files, `ikaga workflow run <id>` runs one.

```
ikaga: do from the terminal what Ikaga's app does. It talks to Ikaga
running on this Mac, and prints JSON; --text prints for people.

Requests (read-only: answering stays with the person, in the app)
  ikaga approvals [--status pending|allowed|denied|answered|expired|cancelled] [--limit N]
  ikaga approval show <id>
  ikaga approval wait <id> [--timeout 10m]    until it's answered or expires

Account
  ikaga status                                signed in, connected, Away, this Mac
  ikaga away on|off
  ikaga signin show <code|link>               another device's sign-in to Ikaga
  ikaga signin approve <code|link>            sign it in, once the person says yes
                                              in the terminal
  ikaga signin deny <code|link>
  ikaga e2e status                            end-to-end encryption here: off, on or locked,
                                              and the code a Mac approves this computer by
  ikaga e2e unlock <recovery code|passphrase> unlock it here; piped in, it stays out of
                                              the shell's history

On a Linux server, running ikagad
  ikaga login                                 sign this computer in to Mon: approve its code
                                              on your Mac or iPhone
  ikaga logout                                sign it out
  ikaga doctor                                what it needs to take tasks, and what's wrong

Tasks: a prompt sent to a project on one of your Macs
  ikaga computers                             the Macs, their projects, accounts and skills
  ikaga computer remove <computer>
  ikaga computer rename <computer> [<alias>]  shows it as alias, its own name with none
  ikaga computer update <computer>            installs Ikaga's newest version and relaunches it
  ikaga tasks [--computer C] [--active] [--limit N] [--parent ID]
                  --parent: only those that coordinator sent
  ikaga task send [--computer C] [--project P] [--account A] [--mode M]
                  [--model M] [--effort E] [--context N] [--fast | --no-fast]
                  [--template T] [--file PATH]... [--after ID | --at TIME]
                  [--every WHEN | --cron LINE] [--name N] <prompt>...
                  each prompt a task; C, P, A and M by id or name, this Mac and its
                  last ones when left out, Run when no mode; A auto, on a Mac of several Claude
                  Code accounts, picks one as the task starts; M, E, N and fast
                  as ikaga computers lists the account's models, efforts,
                  contexts and fast mode, its default model when none given;
                  --no-fast turns off the fast mode Codex's own settings may
                  turn on;
                  --after waits for that task to be done, then runs the prompts
                  one after another, cancelled if one before fails; --at
                  starts the first at 15:04, 2006-01-02 15:04 or in 30m,
                  the others one after another; --every keeps them as a
                  schedule, sent each time, as 12:00 (every day), weekdays
                  9:00, mon 9:00, mon,wed,fri 9:00, mon-sat 9:00, hour,
                  "hour 11:00-21:00", "weekdays hour 9:00-18:00", 15m or
                  2h, and --cron as a crontab line, both in the Mac's time
                  zone
  ikaga task show <id>
  ikaga task inspect <id> [--screen]          read only: where it runs, Ikaga's step and
                                              why, what its agent reports through hc,
                                              its requests and background tasks, and
                                              where they disagree; --screen adds what
                                              its pane shows, its screen alone; a
                                              coordinator's id too
  ikaga task check [--computer NAME]          read only: the tasks and coordinators going on,
                                              on every computer or one, by what to look
                                              into first: status disagrees, a background
                                              wait with no progress confirmed, what can't
                                              be told (offline, Mon or the pane out of
                                              reach), going on, and waiting as expected
                                              (paused, scheduled, Go, an answer, a usage
                                              limit). Each says where it runs, its phase,
                                              why and what tells so, an age as an age,
                                              never a hang; ikaga task inspect <id>
                                              looks at one. One hc listing for all, no
                                              screens; --text for people
  ikaga task wait <id> [--timeout 30m] [--final]
                  until it's over, waits for Go or needs the person; --final
                  until it's over
  ikaga task go <id> [--note TEXT]            say Go to an analysis
  ikaga task cancel <id>
  ikaga task pause <id>                       interrupt its agent as it works, which
                                              waits in its pane, messages held
  ikaga task continue <id> [<text>]           go on with a paused task: the agent
                                              gets text, else "continue"
  ikaga task take-over <id>                   Ikaga lets go of it, its agent left
                                              in its pane for you, and it ends done
  ikaga task steer <id> <text>                a message for the agent at once
  ikaga task queue <id> <text>                a message for when its turn ends,
                                              or a follow-up once it's over, which
                                              resumes its agent's session
  ikaga task unsend <id> <message-id>

Coordinators: a project's long conversation with an agent that plans the work,
sends tasks for it and follows them, without editing files itself
  ikaga coordinators                          those not stopped, with their projects
  ikaga coordinator start [--computer C] [--project P] [--account A]
      [--model M] [--effort E] [--context C] [--fast | --no-fast] <prompt>
                                              start the project's, or write to the
                                              one it has; it keeps the account and
                                              model for its life, by default those
                                              of its Mac's Settings › Computers
  ikaga coordinator show [<id>] [--computer C] [--project P]
                                              it, its conversation and its tasks
  ikaga coordinator say <id> <text>           write to it: it goes on once its turn ends
  ikaga coordinator new-session [<id>] [--summary] [--computer C] [--project P]
                                              once its turn ends, its agent starts a
                                              new session, told its progress and
                                              tasks; --summary adds where its last
                                              session's transcript is, and its last
                                              turns. Without an id, the coordinator
                                              it runs in, else the project's
  ikaga coordinator stop <id> [--all]         stop it; --all cancels its tasks going on
  ikaga coordinator go on|off|default [--project P]
                                              whether coordinators, or the
                                              project's, may say Go to their tasks
                                              (off unless set)
  A task the coordinator's agent sends with ikaga task send is its own: Ikaga
  tells it as each ends, fails, waits for Go or needs the person. What builds
  on one that's over, it sends with ikaga task queue, a follow-up in its session.
  A coordinator changes only its own tasks, and writes no other coordinator.

Main: your one coordinator of all your projects and Macs, shared by your devices,
which runs on the Mac you choose
  ikaga main                                  it, its Mac and whether that's online
  ikaga main say [--computer C] <text>        write to it; the first message starts
                                              it, on C, else this Mac
  ikaga main new-session [--summary]          as a coordinator's
  ikaga main move --computer C                run it on C from now on: it goes on
                                              there from its progress and last turns
  ikaga main reset [--all] [--forget]         stop it, for the next message to start
                                              another; --all cancels its tasks,
                                              --forget its progress
  ikaga coordinator say main <text> writes it too. Main sends tasks to the Mac
  and project it names, writes the projects' coordinators, and asks you before
  it changes what isn't its own; it never says Go.

Templates, drafts and schedules, shared by your devices
  ikaga templates
  ikaga template add --name N [--mode M] <prompt>
  ikaga template edit <id> [--name N] [--mode M] [--prompt TEXT]
  ikaga template delete <id>
  ikaga drafts
  ikaga draft add [--computer C] [--project P] [--account A] [--mode M] [--model M]
                  [--effort E] [--context N] [--fast | --no-fast] <prompt>
  ikaga draft send <id> [--computer C] [--project P] [--account A] [--mode M]
                  [--model M] [--effort E] [--context N] [--fast | --no-fast]
  ikaga draft delete <id>
  ikaga schedules                             the tasks sent at their times, by
                                              the Mac they go to, each with its
                                              times in words, its next and how
                                              its last tasks went
  ikaga schedule show <id>                    its next times and what it last
                                              sent, by any device, and how
                                              each went
  ikaga schedule on|off <id>                  turn its times on or off
  ikaga schedule run <id>                     send its tasks now
  ikaga schedule delete <id>

Modes: what a task does with its prompt, step by step, shared by your devices
  ikaga modes                                 Run, Analyze and Wait for Go, then yours
  ikaga mode add --name N --step KIND[:TEXT]...
                  KIND prompt (TEXT sent, {prompt} for the task's prompt), analyze
                  (TEXT what to analyze, a verdict asked after it), go (waits for
                  your Go) or implement (as the project's Finish says, TEXT
                  before it); up to 8, in order
  ikaga mode edit <id> [--name N] [--step KIND[:TEXT]]...
                  steps given replace them all; a built-in's change in text only
  ikaga mode delete <id>                      one of yours
  ikaga mode hide|show|reset <id>             a built-in: out of the pickers, back,
                                              or as Ikaga has it

Memory: what tasks carry from one run to the next, shared by your devices;
a task's prompt ends with it. Keep only what a later run can't look up again,
never a secret: Ikaga refuses what looks like a token, key or password.
  ikaga memory [show] [<path>]                its files, or one: instructions.md (the
                                              person's, changed only in the app),
                                              notes/<name>.md, projects/<project>/notes.md
                                              and answers.md, progress/<key>.md
  ikaga memory note [--project P] <text>      a note of its own, or a line of the
                                              notes of P, a folder (. for this one)
                                              or a project's key, as owner/name
  ikaga memory progress [--key K] <text>      where the task this runs in stands, done
                                              and what's next, for its next run: of its
                                              schedule or workflow, else of the task
  ikaga memory forget <path>
  ikaga memory apply <file.json | ->          a JSON list of {"path", "text"}, "" to
                                              forget; piped in, best
  ikaga memory review                         memory and the tasks of the last week,
                                              for the weekly dreaming run

Saved: what an agent saves for the person, from the task it works on, kept
until they delete it in Ikaga, end-to-end encrypted when Ikaga is. Only an
agent of a task Ikaga runs on this computer saves, while the task runs: not
another terminal, not a task's id. Save a note only for what's important
enough to draw the person's attention to, or when they ask: status, summaries,
commit ids and test results go in the task's result (memory is for later
runs); never secrets.
  ikaga note <title> [--body <text> | --body -]
                                              a note: a title of up to 200 characters,
                                              Markdown up to 256 KB, piped in with -
  ikaga artifact <file> [--title T] [--body <text> | -]
                                              publish one file, up to 10 MB (less once
                                              encrypted): a regular file of the task's
                                              project, a git worktree of it, or its
                                              output folder; no folder, link or pattern
  Both take --key K to save once however often they run, and print the id.

Workflows: YAML files in your workflows folder, run by this Mac
  ikaga workflow guide                        how to write one
  ikaga workflow validate [<file|folder>]     check them, here, without the app; with it,
                                              the accounts take their models and efforts
  ikaga workflows                             the folder's and the built-in GitHub one,
                                              on or not, and what's wrong
  ikaga workflow folder <folder>
  ikaga workflow show <id>                    its triggers, inputs, steps, webhooks, runs
  ikaga workflow on|off <id>                  let its triggers start runs, or not
  ikaga workflow run <id> [--input NAME=VALUE]... [--file NAME=PATH]...
                     [--wait [--timeout 30m]]
                  with --wait, until it's over or asks the person
  ikaga runs [--workflow W] [--active] [--limit N]
  ikaga run show|cancel|retry <id>            retry goes on from the step that failed
  ikaga run wait <id> [--timeout 30m]         until it's over or asks the person
  ikaga threads
  ikaga thread show <key>                     its fields and runs
  ikaga secrets                               the names of the workflows' secrets
  ikaga secret set <name> [<value>]           the value piped in, best
  ikaga secret delete <name>

This Mac
  ikaga agents                                agents' config folders, connected or not
  ikaga agent connect|disconnect <folder>
  ikaga agent add <claude|codex|qodercli|grok|agy> <folder>
  ikaga agent forget <folder>
  ikaga agent items <folder>                  what of it can sync to another Mac
  ikaga agent sync <folder> --to <computer>   its sign-in and config, sealed to that Mac:
      [--item <id>]...                        its own items unless --item, into that
      [--into <folder> | --new <folder>]      Mac's first folder of the agent unless
      [--wait [--timeout 2m]]                 --into, or a new one; a Claude
                                              subscription's sign-in doesn't sync. With
                                              --wait, until that Mac tells how each item
                                              went, and whether it replaced what was there
  ikaga agent syncs                           the syncs sent and received lately, newest
                                              first, as Settings › Agents lists them
  ikaga agent restore <sync-id> [--all] [--check]
                  put back what a sync received replaced, from the folder's
                  .ikaga-backup, keeping what's there in a backup of its own; files
                  changed since stay unless --all; --check says what it would do
  ikaga projects
  ikaga project add|hide <folder>
  ikaga project limit <folder> <n | none | default>
                                              how many of its tasks run at a time; the
                                              others wait their turn, queued
  ikaga project default-limit <n | none>      that of the projects without their own
  ikaga project permissions <folder> <auto | bypass | account>
                                              how its tasks ask for permissions,
                                              whatever their account's
  ikaga project root [<folder> | --reset]     the folder whose git repositories are
                                              projects, ~/Projects unless changed
  ikaga take-tasks on|off
  ikaga role manage|runner                    manage: show what waits for you and
                                              manage other devices; runner: only run
                                              tasks, their requests going to your
                                              other devices. It's no permission
  ikaga command set <account> [-- <command>]  how the account starts; none for its own
  ikaga permissions set <account> auto|bypass
                                              how its tasks ask for permissions: auto
                                              mode, where risky actions wait for you,
                                              or bypass, which skips all checks
  ikaga model set <account> [--model M] [--effort E] [--context N] [--fast | --no-fast]
                                              what its tasks run with unless sent with
                                              their own; none for the agent's own
  ikaga auto on|off <account>                 whether Auto may choose the Claude Code
                                              account; one stays in

Watch GitHub, on this Mac: the built-in workflow github, each new item a run
  ikaga github status                         whether it watches, as whom, its projects,
                                              the last look and the log's path
  ikaga github log [--since 2h|3d] [--repo owner/name] [--number N]
                   [--event E] [--limit N]
                  what the looks found, judged, asked and withdrew, and why an
                  item was left alone, oldest first, the newest 100 by
                  default; a week of it is kept, a JSON line each, at the
                  path it prints

Connectors, on this Mac: GitHub; Linear, Sentry, Jira, Schedule and Webhook are coming soon
  ikaga connectors status                     each connector, whether it's connected,
                                              its sources, the last look and the log's path
  ikaga connectors log [--connector C] [--since 2h|3d] [--event E] [--limit N]
                  what the looks found, judged, asked, sent and withdrew,
                  GitHub's too, oldest first, the newest 100 by default

Options
  --text      print for people
  --dev       talk to Ikaga Dev
  --          ends the options: what follows are words, as a prompt or a
              command starting with -
```
