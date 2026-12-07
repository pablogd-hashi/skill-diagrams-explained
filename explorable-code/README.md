# explorable-code

A Claude skill that explains how something behaves with one HTML page you can operate. Give it a repository, a pull request, a web page, a video or a concept.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/how-it-works-dark.svg">
  <img src="docs/how-it-works.svg" alt="You give a repository, a pull request, a video URL, a web page or a concept. explorable.py fetches it into a source folder. The behaviour is recorded or modelled and tested. The kit builds one index.html and check lints it.">
</picture>

1. You name a source and, if you have one, a question.
2. `explorable.py fetch` or `transcript` puts the source on disk: a clone, a diff, a page as text, or captions with timestamps.
3. Claude runs the real code or product in a throwaway environment and records what happened. What cannot be run is modelled, tested, and labelled as a model.
4. `explorable.py build` writes one `index.html` with the kit, icons and data inside it.
5. `explorable.py check` fails the page if it loads anything from the network, has too many words, or does not say what was recorded.

## Prerequisites

| Need | For | Check | Install on macOS |
|---|---|---|---|
| Claude Code | Running the skill | `claude --version` | [claude.com/claude-code](https://claude.com/claude-code) |
| Python 3.9 or later | `explorable.py` (standard library only) | `python3 --version` | Ships with Xcode tools, or `brew install python` |
| git | Cloning a repository from a URL | `git --version` | `xcode-select --install` |
| A browser | Opening the page | | |
| gh, signed in | Pull request URLs only | `gh auth status` | `brew install gh` then `gh auth login` |
| yt-dlp | Video URLs only | `yt-dlp --version` | `brew install yt-dlp` |

To record real behaviour, Claude also needs whatever the source itself needs to run: its language runtime, its test command, or the product binary. The examples here used Python, Node 22, Vault 1.18.3 and OpenSSH. If something is missing, Claude says so and models the behaviour instead of recording it.

## Quickstart

1. Get the repository.

   ```bash
   git clone <this repository> ~/Developer/diagram-skills
   ```

2. Link the skill into Claude Code.

   ```bash
   mkdir -p ~/.claude/skills && ln -s ~/Developer/diagram-skills/explorable-code ~/.claude/skills/explorable-code
   ```

   For one project only, run this inside the project instead:

   ```bash
   mkdir -p .claude/skills && ln -s ~/Developer/diagram-skills/explorable-code .claude/skills/explorable-code
   ```

3. Check the script runs. This lints the five example pages and prints `ok` for each.

   ```bash
   python3 ~/.claude/skills/explorable-code/scripts/explorable.py check ~/.claude/skills/explorable-code/examples/*/index.html
   ```

4. Start Claude Code in any repository and ask a question.

   ```bash
   cd path/to/some-repo && claude
   ```

   ```
   /explorable-code . "what happens to a request when the cache is down?"
   ```

5. Open what it wrote.

   ```bash
   open explorable/*/index.html
   ```

## What it produces

One folder per explanation:

```
explorable/<slug>/
  index.html             the page, self-contained, works offline
  record.* or verify.*   the script that ran the real thing
  observed.* or traces.* what that run returned
  model.js               only if part of the page is a model
  test.*                 checks the model against the recording
```

These five were made with the skill. Each screenshot links to the page source; clone the repository and open the file to operate it.

**A policy question.** Which paths can this Vault token read? Click `api/*` in the policy to drop the slash and watch `api-admin` open up. 60 answers recorded from a Vault dev server.

[![Vault policy page](docs/shots/vault-policy.png)](examples/vault-policy/)

**A walk through code.** One event through a router, line by line. Click Queue to switch it off. Traces recorded from the running code.

[![Event router page](docs/shots/event-router.png)](examples/event-router/)

**A pull request.** Fixed retry delay before, exponential backoff after, on one time axis. Set the first success to `none`.

[![Retry client page](docs/shots/retry-client.png)](examples/retry-client/)

**A concept.** Raft quorum. Press `1`, `2`, `3` to stop servers. Checked against a real five-node cluster.

[![Raft quorum page](docs/shots/raft-quorum.png)](examples/raft-quorum/)

**A talk.** Seven steps from a conference talk on Vault SSH certificates. Set the TTL to `5m` and drag the clock past expiry. Refusals recorded from a real sshd.

[![SSH CA talk page](docs/shots/ssh-ca-talk.png)](examples/ssh-ca-talk/)

Each folder has the source, the tests and the script that made the recording.

## Test it on a repository you do not know

1. Open a terminal in the repository and start Claude Code.

   ```bash
   cd path/to/some-repo && claude
   ```

2. Check the skill is loaded. Type `/` and look for `explorable-code`. If it is missing, the symlink is wrong or Claude Code was already running: restart it.

3. Ask a question about behaviour. Pick something with an input you could change.

   ```
   /explorable-code . "what happens to a request when the cache is down?"
   ```

   With no question, Claude reads the entry points and tests and proposes one.

4. Claude answers with the question it settled on, the object it will follow and how it will get evidence. Correct it here if it picked the wrong thing.

5. It writes `explorable/<slug>/` with `index.html`, the recording script and the recorded data. Open the page.

   ```bash
   open explorable/*/index.html
   ```

6. Judge it with these four checks.
   - Before touching anything, can you see the answer for the default case?
   - Does each control change something you could change in the real system?
   - Does the note at the bottom say what was recorded, with which version?
   - Is there a sentence you would not say to a colleague? Tell Claude which one.

7. Run the lint yourself.

   ```bash
   python3 ~/.claude/skills/explorable-code/scripts/explorable.py check explorable/*/index.html
   ```

## Other sources

A GitHub repository you have not cloned:

```
/explorable-code https://github.com/owner/repo "how does a job get retried?"
```

A pull request:

```
/explorable-code https://github.com/owner/repo/pull/123
```

A talk. Give a time range if you want one part:

```
/explorable-code https://www.youtube.com/watch?v=1TkI3puub-M 06:36-12:05
```

An article or a documentation page:

```
/explorable-code https://developer.hashicorp.com/vault/docs/secrets/databases "for DevOps engineers who have not used Vault"
```

A concept:

```
/explorable-code "Terraform state, for developers who know cloud APIs"
```

The intake commands also work without Claude, which is a quick way to see what it will read:

```bash
python3 ~/.claude/skills/explorable-code/scripts/explorable.py transcript "https://www.youtube.com/watch?v=1TkI3puub-M" --out /tmp/talk --storyboard
```

```bash
python3 ~/.claude/skills/explorable-code/scripts/explorable.py fetch https://github.com/owner/repo --out /tmp/repo
```

## What it will not do

- Fetch pages behind a login or a bot check. Give it the text.
- Run a fetched repository's scripts without reading them, or touch real hosts or credentials.
- Present a model as a recording. The note line says which is which.
- Read a video without captions. Auto captions mishear product names, so quotes carry timestamps.

## Layout

| Path | Contents |
|---|---|
| `SKILL.md` | The workflow Claude follows |
| `reference/page.md` | What goes on a page, the shapes, the text budget |
| `reference/voice.md` | How the text should read, from the author's talk and articles |
| `reference/intake.md` | What to do with each kind of source |
| `reference/research.md` | Sources studied, existing tools, what was and was not inspected |
| `assets/` | The kit and the Flight icons (MPL-2.0) |
| `scripts/explorable.py` | `transcript`, `fetch`, `build`, `check`, `icons` |
| `examples/` | Five pages with source, tests and recordings |
| `build-examples.sh` | Runs every example's tests and rebuilds its page |
