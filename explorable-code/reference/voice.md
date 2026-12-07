# How the text should read

The page should sound like Pablo explaining it at a whiteboard, with most of the words removed. This file records what his own material does, with sources, and the rules that follow from it. Human review decides whether a page sounds right. `check` only catches the obvious.

## Sources

Read in full for this file:

- Talk: "Managing Ansible Automation Platform (AAP) credentials at scale with Vault", HashiCorp YouTube, published 2026-03-09, 24 min. Auto-generated captions only, so product names are often misheard. Timestamps below are from those captions.
- "My First Software Factory", Medium, 2026-11-23.
- "Spec-Driven Vault Onboarding with Cursor", Medium, 2026-08-03.

Read in part: "Identity and Trust for AI Workloads" (2026-01-22) and "Designing a RAG Platform in OpenShift" (2026-03-31). These two use American spelling and a more polished register than the later articles, so they carry less weight here. Pablo should say whether they went through an editor or a draft tool.

Not read, kept as a holdout to test these rules against later: "Agent Identity on Vercel with HashiCorp Vault", "Using Cursor Cloud Agents for Observability Triage", "AI Observability: Tracing smolagents with SPIFFE and OTel", "Native Telemetry in Consul Service Mesh with Envoy", "PromptOps: AI reasoning for Infra Workflows".

Not accessible: the HashiCorp blog post for the talk (bot check). No article titled "Zero Instrumentation Observability" was found on the site or the feed.

## What he does

**Starts from the situation, then the problem.** The talk spends 02:18 to 04:47 on static SSH keys before Vault appears: "the keys are usually static and they never expire" (03:29). The onboarding article opens in a customer workshop, at the whiteboard.

**Says what he assumes, and gives a refresher when needed.** "Before we talk about SSH engine in particular, I would like to just do a sort of a refresher of how Vault works" (04:51).

**Defines a term at the moment he needs it, in a few words.** "When I say CA, I refer to certificate authority" (06:38). "Each request gets its own Git worktree (a separate copy of the repo)" (Software Factory).

**Offers two options and picks one.** "You have two options here" (06:49). "You find in organizations two kind of patterns" (03:00).

**Uses real values.** "Five minutes, half an hour, an hour" (10:52). "All 36 gate checks passed." "It takes around ten seconds." "Rejected in about 30 seconds."

**Points at the picture.** "This is in green" (09:34). "You see the difference in colour, right?" (10:40).

**Shows it not working, then working.** "Nothing happens, right? So there is no application yet running" then "Yeah, perfect. So now works" (20:53 to 21:05). "vault -version. Now I have Vault installed here" (17:59).

**Trusts a result over an opinion.** "I don't want an agent telling me 'the implementation looks correct.'" "I like this much more than reading a policy and thinking 'looks good to me'."

**Says what it is not.** "I don't want to oversell this as a security boundary, because honestly it isn't even close to that." "It hasn't been tested in production at all." "For simplicity, I am not testing the Kubernetes login itself."

**Reports surprises.** "I wasn't expecting that decision to come up from the agent."

**Lets components speak, in talks.** "Vault can actually tell a platform: yes, you are allowed to request signing keys from me" (05:59). This is a spoken habit. On a page, state the rule instead: "The token's policy allows signing."

**Writes plainly.** First person. "So" to move on. Parentheses for asides. British spelling in the recent articles (organising, authorised, learnt). Pasted terminal output instead of a description of it.

## Rules for a page

1. Say what happened to what. "The event is stored." "Vault returns a token."
2. One sentence per step. If a step needs two, the second is a fact, not a comment on the first.
3. Use the value. "Expired at 09:05", not "the certificate is no longer valid".
4. Name a new term once, where it first matters, in the reader's words.
5. Show the output. A status code or a log line beats a sentence about it.
6. Put limits in the note line in plain words: what was run, what was not.
7. British spelling. No em dashes or en dashes. No emoji.
8. Do not copy fillers or caption errors from a transcript. Keep his order and his examples.

## What to cut

These are what make a page read as generated. All of them appeared in earlier drafts of the examples and were removed.

| Cut | Why | Instead |
|---|---|---|
| "The same four attempts, spread over time" | A title with a twist | `retry-client PR: when the retries happen` |
| "Vault signs the key. The host trusts Vault." | Paired slogans | `Vault SSH CA with AAP: signing an existing key` |
| "Nothing in this code notices." | A dramatic closing line | The outcome boxes: stored, not published, acked |
| "There is nothing to spare: one more failure and writes stop." | Explains what the bar already shows | `Majority of 5 is 3.` |
| "What this page does not cover", six bullets | A disclaimer section | One note line |
| A kicker above the title, a footer of shortcuts | Furniture | Nothing |
| A paragraph under each control change | The figure changed already | One short line, or none |
| "It is worth noting", "not just X but Y", "under the hood", "seamless", "robust" | Filler | Delete |

A sentence stays only if the figure cannot say it.
