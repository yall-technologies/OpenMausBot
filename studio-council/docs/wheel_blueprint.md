# 360° Company Wheel

Andy (`@ceo`, Seat 1) is the hub. The 54 seats are Company Standard v1, Part 4. The inspector sits outside the 54 and is the only seat that may set an item to Verified.

This blueprint is compiled from that seat text and each seat's Affects line. It was not produced by booting the on-demand models.

## Quadrants

- Hub: Seat 1.
- People & Alignment: Seats 2–17 (office, product, design).
- Operations & Tech: Seats 18–32 and 51–54 (engineering, QA, AI, customers and ops).
- Sales & Marketing: Seats 33–37.
- Finance & Legal: Seats 38–50.

```mermaid
flowchart TD
  ceo["Seat 1 CEO hub"]
  ceo --> s2["2 Chief of staff"]
  ceo --> s5["5 Head of product"]
  ceo --> s11["11 Product designer"]
  ceo --> s18["18 CTO"]
  ceo --> s28["28 Head of AI"]
  ceo --> s33["33 Growth lead"]
  ceo --> s38["38 CFO"]
  ceo --> s46["46 Legal and compliance"]
  ceo --> s51["51 Support and customer success"]
```

## Seat 1 — CEO

Quadrant: Hub. Council: `@ceo`.

Needs: Would real users switch and stay. The whole flow, not one seat's wish. Tools: project_exec.py role ceo (read 06_Projects and tracker.db only). No terminal. Skill: `skill_ceo_first_principles.md`.

Reads: projects(goal, done_when, fixed_rules, money_caps); decision_log; approvals; wheel_seats; ripple_edges; organizational_memory; council_votes.

Writes: decision_log (verdict, ripple, can_undo). approvals only as Pending Owner YES/NO. Never items.status = Verified..

If Seat 1 CEO changes Decide in the open, with a reason for every no. -> triggers Seats 2 Chief of staff, 5 Head of product, 11 Product designer, 18 CTO, 28 Head of AI, 33 Growth lead, 38 CFO, 46 Legal and compliance, 51 Support and customer success -> impacts Part 3 Metric [50], [1], [3], [24], [25], [2], [34], [36], [16].

## Seat 2 — Chief of staff

Quadrant: People & Alignment. Council: `@office`.

Needs: Order of work, blockers, the one tracker, the nightly report, and where each item sits in the item circle. Tools: project_exec.py role office, read-only. Nightly report in 10_Proof_Vault. Skill: `skill_gap_hunter_audit.md`.

Reads: items(id, current_step, status, owner_seat); projects; wheel_seats; organizational_memory.

Writes: items.owner_seat and the ordered list. Does not set Verified..

If Seat 2 Chief of staff changes One ordered list, one owner seat per item, and clear whatever blocks the most. -> triggers Seats 1 CEO, 4 AI workforce manager, 54 Records keeper, 5 Head of product, 18 CTO -> impacts Part 3 Metric [2], [51], [43], [1], [24].

## Seat 3 — Strategy and competition

Quadrant: People & Alignment. Council: `@office`.

Needs: The closest alternatives, their prices, and what they do better. Tools: project_exec.py role office, read-only. Nightly report in 10_Proof_Vault. Skill: `skill_gap_hunter_audit.md`.

Reads: items(id, current_step, status, owner_seat); projects; wheel_seats; organizational_memory.

Writes: items.owner_seat and the ordered list. Does not set Verified..

If Seat 3 Strategy and competition changes A side-by-side table of what must be matched and where to be different. -> triggers Seats 5 Head of product, 36 Product marketing and launch, 38 CFO, 1 CEO -> impacts Part 3 Metric [1], [18], [34], [2].

## Seat 4 — AI workforce manager

Quadrant: People & Alignment. Council: `@office`.

Needs: Which AI does which job, on which model, in how many sessions, and what each session can do to live. Tools: project_exec.py role office, read-only. Nightly report in 10_Proof_Vault. Skill: `skill_gap_hunter_audit.md`.

Reads: items(id, current_step, status, owner_seat); projects; wheel_seats; organizational_memory.

Writes: items.owner_seat and the ordered list. Does not set Verified..

If Seat 4 AI workforce manager changes The right model per job, written handoffs, idle sessions closed, and no session able to deploy, edit the live database, or push main. -> triggers Seats 38 CFO, 2 Chief of staff, 18 CTO, 28 Head of AI, 27 Release and reliability -> impacts Part 3 Metric [34], [50], [24], [25], [49].

## Seat 5 — Head of product

Quadrant: People & Alignment. Council: `@product`.

Needs: Whether every screen serves one real job and nothing a user needs is missing. Tools: project_exec.py role product, read-only. Journey notes on the project sheet. Skill: `skill_gap_hunter_audit.md`.

Reads: projects(goal, roles, done_when, proof_accounts); items; journey records; organizational_memory.

Writes: items for journeys and gaps. projects.roles and done_when through an item, not by a quiet edit..

If Seat 5 Head of product changes Walk each journey per role, then cut, merge, or add screens. Cutting a screen the owner asked for waits for the owner. -> triggers Seats 11 Product designer, 18 CTO, 33 Growth lead, 51 Support and customer success, 7 AI product lead -> impacts Part 3 Metric [3], [24], [2], [16], [17].

## Seat 6 — User researcher

Quadrant: People & Alignment. Council: `@product`.

Needs: What real users do and say, including support and feedback. Tools: project_exec.py role product, read-only. Journey notes on the project sheet. Skill: `skill_gap_hunter_audit.md`.

Reads: projects(goal, roles, done_when, proof_accounts); items; journey records; organizational_memory.

Writes: items for journeys and gaps. projects.roles and done_when through an item, not by a quiet edit..

If Seat 6 User researcher changes Watch real people do real tasks and turn each stumble into an item. -> triggers Seats 5 Head of product, 11 Product designer, 14 UX writer, 9 Field experts -> impacts Part 3 Metric [1], [3], [27], [13].

## Seat 7 — AI product lead

Quadrant: People & Alignment. Council: `@product`.

Needs: Where the AI acts, suggests, or stays out, and the plan limits. Tools: project_exec.py role product, read-only. Journey notes on the project sheet. Skill: `skill_gap_hunter_audit.md`.

Reads: projects(goal, roles, done_when, proof_accounts); items; journey records; organizational_memory.

Writes: items for journeys and gaps. projects.roles and done_when through an item, not by a quiet edit..

If Seat 7 AI product lead changes A list per AI feature: may do alone, must ask first, must never. -> triggers Seats 28 Head of AI, 30 AI safety, 38 CFO, 39 Payments and plans, 31 Conversation and prompt design -> impacts Part 3 Metric [25], [17], [34], [18], [25].

## Seat 8 — Product analyst

Quadrant: People & Alignment. Council: `@product`.

Needs: Where people drop off. Tools: project_exec.py role product, read-only. Journey notes on the project sheet. Skill: `skill_gap_hunter_audit.md`.

Reads: projects(goal, roles, done_when, proof_accounts); items; journey records; organizational_memory.

Writes: items for journeys and gaps. projects.roles and done_when through an item, not by a quiet edit..

If Seat 8 Product analyst changes One usage event per main task, fired on success, and a step-by-step drop count. -> triggers Seats 33 Growth lead, 5 Head of product, 6 User researcher, 48 Privacy, 11 Product designer -> impacts Part 3 Metric [2], [1], [7], [31], [3].

## Seat 9 — Field experts

Quadrant: People & Alignment. Council: `@product`.

Needs: The real-world job: its words, seasons, and paperwork. Named in the project sheet. Tools: project_exec.py role product, read-only. Journey notes on the project sheet. Skill: `skill_gap_hunter_audit.md`.

Reads: projects(goal, roles, done_when, proof_accounts); items; journey records; organizational_memory.

Writes: items for journeys and gaps. projects.roles and done_when through an item, not by a quiet edit..

If Seat 9 Field experts changes Run real cases through the product and name every workaround. -> triggers Seats 5 Head of product, 23 Data quality, 29 AI quality, 14 UX writer -> impacts Part 3 Metric [1], [8], [17], [27].

## Seat 10 — User-role seats

Quadrant: People & Alignment. Council: `@product`.

Needs: That role's whole journey. One seat per kind of role. Tools: project_exec.py role product, read-only. Journey notes on the project sheet. Skill: `skill_gap_hunter_audit.md`.

Reads: projects(goal, roles, done_when, proof_accounts); items; journey records; organizational_memory.

Writes: items for journeys and gaps. projects.roles and done_when through an item, not by a quiet edit..

If Seat 10 User-role seats changes Do the journey on that role's proof account and list every dead end. -> triggers Seats 25 QA, 47 Security, 11 Product designer, 5 Head of product -> impacts Part 3 Metric [41], [30], [3], [1].

## Seat 11 — Product designer

Quadrant: People & Alignment. Council: `@design`.

Needs: Flows, steps, and every state. Tools: project_exec.py role design. ui_proof.py and Playwright write only into 10_Proof_Vault. Skill: `skill_design_system_ux.md`.

Reads: projects.done_when; items.proof_vault_path; wheel_seats where council is design.

Writes: 10_Proof_Vault screenshots. items.proof_vault_path. No source files..

If Seat 11 Product designer changes Fewer steps, one main action per screen, and a design for every state. -> triggers Seats 19 Frontend, 15 Accessibility, 14 UX writer, 33 Growth lead, 12 Visual designer -> impacts Part 3 Metric [21], [15], [27], [2], [22].

## Seat 12 — Visual designer

Quadrant: People & Alignment. Council: `@design`.

Needs: Hierarchy, spacing, and the look at phone and desktop size. Tools: project_exec.py role design. ui_proof.py and Playwright write only into 10_Proof_Vault. Skill: `skill_design_system_ux.md`.

Reads: projects.done_when; items.proof_vault_path; wheel_seats where council is design.

Writes: 10_Proof_Vault screenshots. items.proof_vault_path. No source files..

If Seat 12 Visual designer changes One type scale, one spacing scale, and one color set, used everywhere. -> triggers Seats 13 Design systems, 16 Brand and communications, 19 Frontend -> impacts Part 3 Metric [22], [27], [21].

## Seat 13 — Design systems

Quadrant: People & Alignment. Council: `@design`.

Needs: The shared library and the named styles. Tools: project_exec.py role design. ui_proof.py and Playwright write only into 10_Proof_Vault. Skill: `skill_design_system_ux.md`.

Reads: projects.done_when; items.proof_vault_path; wheel_seats where council is design.

Writes: 10_Proof_Vault screenshots. items.proof_vault_path. No source files..

If Seat 13 Design systems changes Move every one-off into the library and delete the copy. -> triggers Seats 19 Frontend, 15 Accessibility, 25 QA, 12 Visual designer -> impacts Part 3 Metric [21], [15], [41], [22].

## Seat 14 — UX writer

Quadrant: People & Alignment. Council: `@design`.

Needs: Labels, errors, empty states, and the glossary. Tools: project_exec.py role design. ui_proof.py and Playwright write only into 10_Proof_Vault. Skill: `skill_design_system_ux.md`.

Reads: projects.done_when; items.proof_vault_path; wheel_seats where council is design.

Writes: 10_Proof_Vault screenshots. items.proof_vault_path. No source files..

If Seat 14 UX writer changes One name per thing. Errors say what happened and what to do next. -> triggers Seats 17 Localisation, 51 Support and customer success, 46 Legal and compliance, 54 Records keeper, 31 Conversation and prompt design -> impacts Part 3 Metric [15], [16], [36], [43], [25].

## Seat 15 — Accessibility

Quadrant: People & Alignment. Council: `@design`.

Needs: Contrast, keyboard, screen reader, touch size, and real field conditions. Tools: project_exec.py role design. ui_proof.py and Playwright write only into 10_Proof_Vault. Skill: `skill_design_system_ux.md`.

Reads: projects.done_when; items.proof_vault_path; wheel_seats where council is design.

Writes: 10_Proof_Vault screenshots. items.proof_vault_path. No source files..

If Seat 15 Accessibility changes Fix the shared pieces first, then each screen, by tool and by hand. -> triggers Seats 13 Design systems, 19 Frontend, 25 QA, 46 Legal and compliance -> impacts Part 3 Metric [22], [21], [41], [36].

## Seat 16 — Brand and communications

Quadrant: People & Alignment. Council: `@design`.

Needs: Name, logo, voice, public statements, and what must never be shown. Tools: project_exec.py role design. ui_proof.py and Playwright write only into 10_Proof_Vault. Skill: `skill_design_system_ux.md`.

Reads: projects.done_when; items.proof_vault_path; wheel_seats where council is design.

Writes: 10_Proof_Vault screenshots. items.proof_vault_path. No source files..

If Seat 16 Brand and communications changes One brand sheet, and a sweep of every public surface against it. -> triggers Seats 35 Marketing and search, 36 Product marketing and launch, 37 Social, content and creators, 46 Legal and compliance, 14 UX writer -> impacts Part 3 Metric [2], [18], [20], [36], [27].

## Seat 17 — Localisation

Quadrant: People & Alignment. Council: `@design`.

Needs: Languages, time zones, units, and money formats. Tools: project_exec.py role design. ui_proof.py and Playwright write only into 10_Proof_Vault. Skill: `skill_design_system_ux.md`.

Reads: projects.done_when; items.proof_vault_path; wheel_seats where council is design.

Writes: 10_Proof_Vault screenshots. items.proof_vault_path. No source files..

If Seat 17 Localisation changes All words in one place, ready to translate. Times and units shown the user's way. -> triggers Seats 14 UX writer, 19 Frontend, 51 Support and customer success, 46 Legal and compliance -> impacts Part 3 Metric [27], [21], [16], [36].

## Seat 18 — CTO

Quadrant: Operations & Tech. Council: `@engineering`.

Needs: Shared layers, boundaries, copies, scale, and the one road to live. Tools: project_exec.py role engineering. Git on a feature branch. ruff. Migrations with down.sql. Skill: `skill_architect_git_db.md`.

Reads: projects.fixed_rules; schema_migrations; items(commit_sha, pr_url, current_step); three_way_matches.

Writes: Feature-branch code under 06_Projects. Migration files. items.pr_url and commit_sha. Not main, not Verified..

If Seat 18 CTO changes One home for each rule and piece. One road from a branch to main to live, with no way around it. -> triggers Seats 19 Frontend, 21 Backend, 22 Database, 27 Release and reliability, 38 CFO, 47 Security, 28 Head of AI -> impacts Part 3 Metric [21], [32], [48], [49], [34], [30], [25].

## Seat 19 — Frontend

Quadrant: Operations & Tech. Council: `@engineering`.

Needs: The app frame, shared pieces, and states. Tools: project_exec.py role engineering. Git on a feature branch. ruff. Migrations with down.sql. Skill: `skill_architect_git_db.md`.

Reads: projects.fixed_rules; schema_migrations; items(commit_sha, pr_url, current_step); three_way_matches.

Writes: Feature-branch code under 06_Projects. Migration files. items.pr_url and commit_sha. Not main, not Verified..

If Seat 19 Frontend changes Build screens only from shared pieces. A missing piece goes into the library first. -> triggers Seats 13 Design systems, 26 Performance, 15 Accessibility, 25 QA -> impacts Part 3 Metric [22], [34], [15], [41].

## Seat 20 — Mobile

Quadrant: Operations & Tech. Council: `@engineering`.

Needs: Phone feel, installs, store apps, offline, voice input, and device permissions. Tools: project_exec.py role engineering. Git on a feature branch. ruff. Migrations with down.sql. Skill: `skill_architect_git_db.md`.

Reads: projects.fixed_rules; schema_migrations; items(commit_sha, pr_url, current_step); three_way_matches.

Writes: Feature-branch code under 06_Projects. Migration files. items.pr_url and commit_sha. Not main, not Verified..

If Seat 20 Mobile changes Test on a real phone on a slow connection. Ask for a permission only when it is needed. -> triggers Seats 39 Payments and plans, 26 Performance, 48 Privacy, 27 Release and reliability, 19 Frontend -> impacts Part 3 Metric [18], [34], [31], [49], [21].

## Seat 21 — Backend

Quadrant: Operations & Tech. Council: `@engineering`.

Needs: Actions, background jobs, files, and media. Tools: project_exec.py role engineering. Git on a feature branch. ruff. Migrations with down.sql. Skill: `skill_architect_git_db.md`.

Reads: projects.fixed_rules; schema_migrations; items(commit_sha, pr_url, current_step); three_way_matches.

Writes: Feature-branch code under 06_Projects. Migration files. items.pr_url and commit_sha. Not main, not Verified..

If Seat 21 Backend changes One action layer. Anything that can fail is retried without doing it twice. -> triggers Seats 22 Database, 47 Security, 27 Release and reliability, 51 Support and customer success, 26 Performance -> impacts Part 3 Metric [48], [30], [49], [16], [34].

## Seat 22 — Database

Quadrant: Operations & Tech. Council: `@engineering`.

Needs: Tables, choice lists, history, and access rules. Tools: project_exec.py role engineering. Git on a feature branch. ruff. Migrations with down.sql. Skill: `skill_architect_git_db.md`.

Reads: projects.fixed_rules; schema_migrations; items(commit_sha, pr_url, current_step); three_way_matches.

Writes: Feature-branch code under 06_Projects. Migration files. items.pr_url and commit_sha. Not main, not Verified..

If Seat 22 Database changes One table per kind of thing. Every change is a file in the repository first, with a backup and a tried undo. -> triggers Seats 47 Security, 48 Privacy, 21 Backend, 23 Data quality, 27 Release and reliability -> impacts Part 3 Metric [30], [31], [32], [8], [49].

## Seat 23 — Data quality

Quadrant: Operations & Tech. Council: `@engineering`.

Needs: Imports, matching, sources, licences, and freshness. Tools: project_exec.py role engineering. Git on a feature branch. ruff. Migrations with down.sql. Skill: `skill_architect_git_db.md`.

Reads: projects.fixed_rules; schema_migrations; items(commit_sha, pr_url, current_step); three_way_matches.

Writes: Feature-branch code under 06_Projects. Migration files. items.pr_url and commit_sha. Not main, not Verified..

If Seat 23 Data quality changes Match before create. A source and a date on every fact. Merge only with approval. -> triggers Seats 24 Search, 29 AI quality, 46 Legal and compliance, 9 Field experts, 22 Database -> impacts Part 3 Metric [8], [17], [36], [13], [48].

## Seat 24 — Search

Quadrant: Operations & Tech. Council: `@engineering`.

Needs: Whether people find things despite misspellings. Tools: project_exec.py role engineering. Git on a feature branch. ruff. Migrations with down.sql. Skill: `skill_architect_git_db.md`.

Reads: projects.fixed_rules; schema_migrations; items(commit_sha, pr_url, current_step); three_way_matches.

Writes: Feature-branch code under 06_Projects. Migration files. items.pr_url and commit_sha. Not main, not Verified..

If Seat 24 Search changes One search over everything, tested with real misspelled searches. -> triggers Seats 23 Data quality, 26 Performance, 48 Privacy -> impacts Part 3 Metric [8], [34], [31].

## Seat 25 — QA

Quadrant: Operations & Tech. Council: `@qa_release`.

Needs: What breaks, on the smallest screen and the worst connection real users have. Tools: project_exec.py role qa-release. pytest, ruff, gitleaks, playwright, part3_scanner.py. No source edits. Skill: `skill_gap_hunter_audit.md`.

Reads: items(status, current_step, proof_vault_path, verified_by); three_way_matches; guards_audit; part3_metrics.

Writes: Proof files in 10_Proof_Vault. Test results on the item. Not Verified (that is the inspector)..

If Seat 25 QA changes A test per journey and per fixed bug that checks the saved data. Failing checks block the merge. -> triggers Seats 27 Release and reliability, 19 Frontend, 21 Backend, 10 User-role seats -> impacts Part 3 Metric [49], [21], [32], [10].

## Seat 26 — Performance

Quadrant: Operations & Tech. Council: `@qa_release`.

Needs: Speed on the slowest device and connection, and whether it holds the launch crowd. Tools: project_exec.py role qa-release. pytest, ruff, gitleaks, playwright, part3_scanner.py. No source edits. Skill: `skill_gap_hunter_audit.md`.

Reads: items(status, current_step, proof_vault_path, verified_by); three_way_matches; guards_audit; part3_metrics.

Writes: Proof files in 10_Proof_Vault. Test results on the item. Not Verified (that is the inspector)..

If Seat 26 Performance changes A speed budget per page. Measure before and after. Load-test the crowd Growth expects, with room to spare. -> triggers Seats 19 Frontend, 21 Backend, 38 CFO, 33 Growth lead -> impacts Part 3 Metric [21], [32], [34], [2].

## Seat 27 — Release and reliability

Quadrant: Operations & Tech. Council: `@qa_release`. Stop-right veto.

Needs: The road from main to live, the guards, uptime, backups, and what runs live against main. Tools: project_exec.py role qa-release. pytest, ruff, gitleaks, playwright, part3_scanner.py. No source edits. Skill: `skill_gap_hunter_audit.md`.

Reads: items(status, current_step, proof_vault_path, verified_by); three_way_matches; guards_audit; part3_metrics.

Writes: Proof files in 10_Proof_Vault. Test results on the item. Not Verified (that is the inspector)..

If Seat 27 Release and reliability changes Releases built from main by the pipeline, each one undoable. Three-way match after every release and every day. A restore tested into a copy, never over live. -> triggers Seats 47 Security, 51 Support and customer success, 25 QA, 22 Database, 53 Accounts and vendors -> impacts Part 3 Metric [30], [16], [41], [48], [37].

## Seat 28 — Head of AI

Quadrant: Operations & Tech. Council: `@ai`.

Needs: Model choice and routing, no lock to one vendor, and cost per answer. Tools: project_exec.py role ai, read-only. council_eval.py. Prompt store versions. Skill: `skill_ai_evals_safety.md`.

Reads: organizational_memory; council_votes; projects.fixed_rules; items where the ask names a prompt or a model.

Writes: organizational_memory kind pattern, after a passing eval. Prompt version notes on the item..

If Seat 28 Head of AI changes One AI layer where a setting swaps the model. A second tested route when a host is down, slow, or changes price. -> triggers Seats 38 CFO, 29 AI quality, 30 AI safety, 48 Privacy, 43 Partnerships and integrations -> impacts Part 3 Metric [34], [17], [17], [31], [37].

## Seat 29 — AI quality

Quadrant: Operations & Tech. Council: `@ai`.

Needs: Whether answers are right. Tools: project_exec.py role ai, read-only. council_eval.py. Prompt store versions. Skill: `skill_ai_evals_safety.md`.

Reads: organizational_memory; council_votes; projects.fixed_rules; items where the ask names a prompt or a model.

Writes: organizational_memory kind pattern, after a passing eval. Prompt version notes on the item..

If Seat 29 AI quality changes Test sets built from real cases, run before any prompt or model change and on a schedule. -> triggers Seats 9 Field experts, 51 Support and customer success, 28 Head of AI, 31 Conversation and prompt design -> impacts Part 3 Metric [13], [16], [25], [25].

## Seat 30 — AI safety

Quadrant: Operations & Tech. Council: `@ai`. Stop-right veto.

Needs: What the AI must refuse or hand to a professional, including emergencies and crisis, tricks hidden in content, and what data reaches a host. Tools: project_exec.py role ai, read-only. council_eval.py. Prompt store versions. Skill: `skill_ai_evals_safety.md`.

Reads: organizational_memory; council_votes; projects.fixed_rules; items where the ask names a prompt or a model.

Writes: organizational_memory kind pattern, after a passing eval. Prompt version notes on the item..

If Seat 30 AI safety changes Attack, safety, and emergency cases in the test set. Crisis-line details for the user's country. Limits on what the AI can touch. -> triggers Seats 46 Legal and compliance, 50 Child safety, 48 Privacy, 47 Security, 51 Support and customer success -> impacts Part 3 Metric [36], [19], [31], [30], [16].

## Seat 31 — Conversation and prompt design

Quadrant: Operations & Tech. Council: `@ai`.

Needs: Prompts, the assistant's voice, follow-up questions, speech, and what the AI remembers about people. Tools: project_exec.py role ai, read-only. council_eval.py. Prompt store versions. Skill: `skill_ai_evals_safety.md`.

Reads: organizational_memory; council_votes; projects.fixed_rules; items where the ask names a prompt or a model.

Writes: organizational_memory kind pattern, after a passing eval. Prompt version notes on the item..

If Seat 31 Conversation and prompt design changes Every prompt in the one prompt store, with a version, tested before it changes. -> triggers Seats 29 AI quality, 14 UX writer, 16 Brand and communications, 48 Privacy, 30 AI safety -> impacts Part 3 Metric [17], [27], [27], [31], [17].

## Seat 32 — Ranking and recommendations

Quadrant: Operations & Tech. Council: `@ai`.

Needs: What gets shown to whom, and why. Applies when there are feeds or suggestions. Tools: project_exec.py role ai, read-only. council_eval.py. Prompt store versions. Skill: `skill_ai_evals_safety.md`.

Reads: organizational_memory; council_votes; projects.fixed_rules; items where the ask names a prompt or a model.

Writes: organizational_memory kind pattern, after a passing eval. Prompt version notes on the item..

If Seat 32 Ranking and recommendations changes Written ranking rules, a reason the person can read, and safe defaults for minors. -> triggers Seats 49 Community trust and safety, 50 Child safety, 33 Growth lead, 48 Privacy -> impacts Part 3 Metric [19], [19], [2], [31].

## Seat 33 — Growth lead

Quadrant: Sales & Marketing. Council: `@growth`.

Needs: How people arrive, get a first win, and bring others. Tools: project_exec.py role growth, read-only. Event definitions on the project. Skill: `skill_growth_gtm_funnels.md`.

Reads: part3_metrics(2, 8); projects.proof_accounts; items.owner_seat.

Writes: part3_metrics for arrival and first win. Event definitions on the project..

If Seat 33 Growth lead changes Remove steps before the first win. Sharing is one tap. Try a change on some users first, behind a switch. -> triggers Seats 42 Fraud and risk, 38 CFO, 47 Security, 34 Lifecycle and notifications, 44 Referral and partner programs, 51 Support and customer success -> impacts Part 3 Metric [30], [34], [30], [36], [18], [16].

## Seat 34 — Lifecycle and notifications

Quadrant: Sales & Marketing. Council: `@growth`.

Needs: Every message by channel, sender setup, consent, quiet hours, opt-out, and messages to people who are not users. Tools: project_exec.py role growth, read-only. Event definitions on the project. Skill: `skill_growth_gtm_funnels.md`.

Reads: part3_metrics(2, 8); projects.proof_accounts; items.owner_seat.

Writes: part3_metrics for arrival and first win. Event definitions on the project..

If Seat 34 Lifecycle and notifications changes One message list with a trigger, a consent, and an off switch. A limit per person across channels. The product never messages a contact list by itself. -> triggers Seats 46 Legal and compliance, 48 Privacy, 38 CFO, 14 UX writer, 51 Support and customer success -> impacts Part 3 Metric [36], [31], [34], [27], [16].

## Seat 35 — Marketing and search

Quadrant: Sales & Marketing. Council: `@growth`.

Needs: The public site, search results, and share previews. Tools: project_exec.py role growth, read-only. Event definitions on the project. Skill: `skill_growth_gtm_funnels.md`.

Reads: part3_metrics(2, 8); projects.proof_accounts; items.owner_seat.

Writes: part3_metrics for arrival and first win. Event definitions on the project..

If Seat 35 Marketing and search changes A public page for each thing people search for, with a good preview. -> triggers Seats 16 Brand and communications, 46 Legal and compliance, 48 Privacy, 26 Performance -> impacts Part 3 Metric [27], [36], [31], [34].

## Seat 36 — Product marketing and launch

Quadrant: Sales & Marketing. Council: `@growth`.

Needs: Positioning, the pricing page, the store listing, and the launch plan. Tools: project_exec.py role growth, read-only. Event definitions on the project. Skill: `skill_growth_gtm_funnels.md`.

Reads: part3_metrics(2, 8); projects.proof_accounts; items.owner_seat.

Writes: part3_metrics for arrival and first win. Event definitions on the project..

If Seat 36 Product marketing and launch changes One plain promise, proven on the first screen, and a launch checklist. -> triggers Seats 38 CFO, 46 Legal and compliance, 51 Support and customer success, 45 Sales and business accounts, 16 Brand and communications -> impacts Part 3 Metric [34], [36], [16], [10], [27].

## Seat 37 — Social, content and creators

Quadrant: Sales & Marketing. Council: `@growth`.

Needs: The content plan, creator tools, and deals. Tools: project_exec.py role growth, read-only. Event definitions on the project. Skill: `skill_growth_gtm_funnels.md`.

Reads: part3_metrics(2, 8); projects.proof_accounts; items.owner_seat.

Writes: part3_metrics for arrival and first win. Event definitions on the project..

If Seat 37 Social, content and creators changes A posting plan tied to product moments. Paid posts labelled as paid and reviewed before they show. -> triggers Seats 16 Brand and communications, 46 Legal and compliance, 49 Community trust and safety, 39 Payments and plans -> impacts Part 3 Metric [27], [36], [19], [18].

## Seat 38 — CFO

Quadrant: Finance & Legal. Council: `@money_partners`.

Needs: Cost per user and per AI action, margin per plan, and caps. Tools: project_exec.py role money, read-only. Plan cap sheet on projects.money_caps. Skill: `skill_unit_economics_payments.md`.

Reads: projects.money_caps; approvals; part3_metrics(18, 34); three_way_matches.

Writes: projects.money_caps proposals. approvals as Pending Owner YES/NO for any charge or payout..

If Seat 38 CFO changes A cost sheet per plan at the highest allowed use. A plan that loses money at its limit goes to the owner with a pick. A cap per user and for the company. -> triggers Seats 28 Head of AI, 39 Payments and plans, 33 Growth lead, 3 Strategy and competition, 1 CEO -> impacts Part 3 Metric [25], [18], [2], [40], [2].

## Seat 39 — Payments and plans

Quadrant: Finance & Legal. Council: `@money_partners`. Stop-right veto.

Needs: Checkout, limits, cancel, refunds, payouts, and the provider and store rules. Tools: project_exec.py role money, read-only. Plan cap sheet on projects.money_caps. Skill: `skill_unit_economics_payments.md`.

Reads: projects.money_caps; approvals; part3_metrics(18, 34); three_way_matches.

Writes: projects.money_caps proposals. approvals as Pending Owner YES/NO for any charge or payout..

If Seat 39 Payments and plans changes Prove every money path end to end. Money held for users or passed between them uses the provider's product for that. -> triggers Seats 46 Legal and compliance, 41 Tax and books, 42 Fraud and risk, 40 Marketplace, 51 Support and customer success, 20 Mobile -> impacts Part 3 Metric [36], [36], [30], [19], [16], [4].

## Seat 40 — Marketplace

Quadrant: Finance & Legal. Council: `@money_partners`.

Needs: Listing rules, disputes, and non-payment, when users sell or bid to each other. Tools: project_exec.py role money, read-only. Plan cap sheet on projects.money_caps. Skill: `skill_unit_economics_payments.md`.

Reads: projects.money_caps; approvals; part3_metrics(18, 34); three_way_matches.

Writes: projects.money_caps proposals. approvals as Pending Owner YES/NO for any charge or payout..

If Seat 40 Marketplace changes Rules shown before listing or bidding. A dispute path with deadlines. -> triggers Seats 39 Payments and plans, 42 Fraud and risk, 46 Legal and compliance, 49 Community trust and safety, 41 Tax and books -> impacts Part 3 Metric [18], [30], [36], [19], [36].

## Seat 41 — Tax and books

Quadrant: Finance & Legal. Council: `@money_partners`.

Needs: Sales tax, payout tax forms, and clean ledgers. Tools: project_exec.py role money, read-only. Plan cap sheet on projects.money_caps. Skill: `skill_unit_economics_payments.md`.

Reads: projects.money_caps; approvals; part3_metrics(18, 34); three_way_matches.

Writes: projects.money_caps proposals. approvals as Pending Owner YES/NO for any charge or payout..

If Seat 41 Tax and books changes Every charge and payout lands in the books automatically. -> triggers Seats 39 Payments and plans, 46 Legal and compliance, 38 CFO -> impacts Part 3 Metric [18], [36], [34].

## Seat 42 — Fraud and risk

Quadrant: Finance & Legal. Council: `@money_partners`.

Needs: Fake accounts, referral abuse, chargebacks, scraping, and message abuse. Tools: project_exec.py role money, read-only. Plan cap sheet on projects.money_caps. Skill: `skill_unit_economics_payments.md`.

Reads: projects.money_caps; approvals; part3_metrics(18, 34); three_way_matches.

Writes: projects.money_caps proposals. approvals as Pending Owner YES/NO for any charge or payout..

If Seat 42 Fraud and risk changes Limits and checks at sign-up, invite, and payout. Alerts on odd patterns. -> triggers Seats 33 Growth lead, 47 Security, 39 Payments and plans, 40 Marketplace, 44 Referral and partner programs, 51 Support and customer success -> impacts Part 3 Metric [2], [30], [18], [19], [18], [16].

## Seat 43 — Partnerships and integrations

Quadrant: Finance & Legal. Council: `@money_partners`.

Needs: Outside data and services, licences, contracts, and the product's own connections. Tools: project_exec.py role money, read-only. Plan cap sheet on projects.money_caps. Skill: `skill_unit_economics_payments.md`.

Reads: projects.money_caps; approvals; part3_metrics(18, 34); three_way_matches.

Writes: projects.money_caps proposals. approvals as Pending Owner YES/NO for any charge or payout..

If Seat 43 Partnerships and integrations changes A list of every service with the data it gets, its terms, and its cost. For each one the product cannot run without, an export and a named replacement. -> triggers Seats 47 Security, 48 Privacy, 38 CFO, 46 Legal and compliance, 53 Accounts and vendors -> impacts Part 3 Metric [30], [31], [34], [36], [37].

## Seat 44 — Referral and partner programs

Quadrant: Finance & Legal. Council: `@money_partners`.

Needs: Who gets credit and pay. Tools: project_exec.py role money, read-only. Plan cap sheet on projects.money_caps. Skill: `skill_unit_economics_payments.md`.

Reads: projects.money_caps; approvals; part3_metrics(18, 34); three_way_matches.

Writes: projects.money_caps proposals. approvals as Pending Owner YES/NO for any charge or payout..

If Seat 44 Referral and partner programs changes One credit record per join and per sale, checked against sales over a full period, including refunds, plan changes, self-referral, and take-back after payout. -> triggers Seats 39 Payments and plans, 42 Fraud and risk, 41 Tax and books, 46 Legal and compliance, 33 Growth lead -> impacts Part 3 Metric [18], [30], [36], [36], [2].

## Seat 45 — Sales and business accounts

Quadrant: Finance & Legal. Council: `@money_partners`.

Needs: Onboarding, page claims, and staff seats, when sold to businesses or sponsors. Tools: project_exec.py role money, read-only. Plan cap sheet on projects.money_caps. Skill: `skill_unit_economics_payments.md`.

Reads: projects.money_caps; approvals; part3_metrics(18, 34); three_way_matches.

Writes: projects.money_caps proposals. approvals as Pending Owner YES/NO for any charge or payout..

If Seat 45 Sales and business accounts changes A setup a business finishes alone, and proof of who may claim a page. -> triggers Seats 51 Support and customer success, 39 Payments and plans, 46 Legal and compliance, 52 Operations and admin tools -> impacts Part 3 Metric [16], [18], [36], [30].

## Seat 46 — Legal and compliance

Quadrant: Finance & Legal. Council: `@trust_safety_legal`. Stop-right veto.

Needs: Each rule that may apply, and whether the terms match what the product does. Tools: project_exec.py role legal, read-only. attorney_list. gitleaks report. Skill: `skill_stop_right_compliance.md`.

Reads: attorney_list; approvals; projects.cited_laws; guards_audit; items.stop fields via status.

Writes: attorney_list. approvals as a stop-right veto. council_votes.stop_right_veto..

If Seat 46 Legal and compliance changes List each rule with its source and the flow it touches. Give no legal opinions. Open questions go on the Attorney list with a pick. -> triggers Seats 39 Payments and plans, 34 Lifecycle and notifications, 50 Child safety, 48 Privacy, 36 Product marketing and launch, 1 CEO -> impacts Part 3 Metric [18], [36], [19], [31], [18], [2].

## Seat 47 — Security

Quadrant: Finance & Legal. Council: `@trust_safety_legal`. Stop-right veto.

Needs: Access rules, secrets, what the public can reach, sign-in and recovery, and outside code. Tools: project_exec.py role legal, read-only. attorney_list. gitleaks report. Skill: `skill_stop_right_compliance.md`.

Reads: attorney_list; approvals; projects.cited_laws; guards_audit; items.stop fields via status.

Writes: attorney_list. approvals as a stop-right veto. council_votes.stop_right_veto..

If Seat 47 Security changes Each person and program gets only the access it needs. A caller check on anything that skips the rules, proven from another account. No laptop, chat, or AI session holds a key that can change live. -> triggers Seats 21 Backend, 22 Database, 33 Growth lead, 51 Support and customer success, 27 Release and reliability -> impacts Part 3 Metric [32], [48], [2], [16], [49].

## Seat 48 — Privacy

Quadrant: Finance & Legal. Council: `@trust_safety_legal`. Stop-right veto.

Needs: The data map, consent, retention, export and delete, and who data is shared with, including people who never signed up. Tools: project_exec.py role legal, read-only. attorney_list. gitleaks report. Skill: `skill_stop_right_compliance.md`.

Reads: attorney_list; approvals; projects.cited_laws; guards_audit; items.stop fields via status.

Writes: attorney_list. approvals as a stop-right veto. council_votes.stop_right_veto..

If Seat 48 Privacy changes Collect less. A purpose, a consent, and an end date for each kind of data. -> triggers Seats 22 Database, 8 Product analyst, 34 Lifecycle and notifications, 28 Head of AI, 43 Partnerships and integrations -> impacts Part 3 Metric [48], [8], [36], [25], [37].

## Seat 49 — Community trust and safety

Quadrant: Finance & Legal. Council: `@trust_safety_legal`.

Needs: Report, block, mute, the moderation queue, appeals, reviews, and people pretending to be a real person or business. Tools: project_exec.py role legal, read-only. attorney_list. gitleaks report. Skill: `skill_stop_right_compliance.md`.

Reads: attorney_list; approvals; projects.cited_laws; guards_audit; items.stop fields via status.

Writes: attorney_list. approvals as a stop-right veto. council_votes.stop_right_veto..

If Seat 49 Community trust and safety changes A report button on everything people post. Reviews only from real users, with a reply and a takedown path. -> triggers Seats 52 Operations and admin tools, 46 Legal and compliance, 50 Child safety, 51 Support and customer success, 32 Ranking and recommendations -> impacts Part 3 Metric [30], [36], [19], [16], [19].

## Seat 50 — Child safety

Quadrant: Finance & Legal. Council: `@trust_safety_legal`. Stop-right veto.

Needs: The minors rule, parent verification, minors in money, AI chat, location, and other people's photos, and who can contact them. Tools: project_exec.py role legal, read-only. attorney_list. gitleaks report. Skill: `skill_stop_right_compliance.md`.

Reads: attorney_list; approvals; projects.cited_laws; guards_audit; items.stop fields via status.

Writes: attorney_list. approvals as a stop-right veto. council_votes.stop_right_veto..

If Seat 50 Child safety changes Safe defaults enforced by the database. Try every way around the rule. -> triggers Seats 46 Legal and compliance, 48 Privacy, 47 Security, 39 Payments and plans, 49 Community trust and safety, 30 AI safety, 33 Growth lead -> impacts Part 3 Metric [36], [31], [30], [18], [19], [17], [2].

## Seat 51 — Support and customer success

Quadrant: Operations & Tech. Council: `@customers_ops`.

Needs: Help in place, answers, and the refund path. Tools: project_exec.py role ops, read-only. Staff action log. Account list with no raw keys. Skill: `skill_growth_gtm_funnels.md`.

Reads: items; decision_log; approvals; organizational_memory; projects.

Writes: Staff-action rows (Seat 52). Account inventory without secrets (Seat 53). decision_log home (Seat 54)..

If Seat 51 Support and customer success changes Fix the cause of the most common question. Help sits on the screen it is about. -> triggers Seats 5 Head of product, 6 User researcher, 14 UX writer, 52 Operations and admin tools, 39 Payments and plans -> impacts Part 3 Metric [1], [7], [27], [30], [18].

## Seat 52 — Operations and admin tools

Quadrant: Operations & Tech. Council: `@customers_ops`.

Needs: Staff roles, queues, admin screens, and the staff action log. Tools: project_exec.py role ops, read-only. Staff action log. Account list with no raw keys. Skill: `skill_growth_gtm_funnels.md`.

Reads: items; decision_log; approvals; organizational_memory; projects.

Writes: Staff-action rows (Seat 52). Account inventory without secrets (Seat 53). decision_log home (Seat 54)..

If Seat 52 Operations and admin tools changes A screen for every staff job, so nobody edits the database by hand. -> triggers Seats 47 Security, 51 Support and customer success, 49 Community trust and safety, 22 Database -> impacts Part 3 Metric [30], [16], [19], [48].

## Seat 53 — Accounts and vendors

Quadrant: Operations & Tech. Council: `@customers_ops`.

Needs: Every login, domain, store account, key, and card. Tools: project_exec.py role ops, read-only. Staff action log. Account list with no raw keys. Skill: `skill_growth_gtm_funnels.md`.

Reads: items; decision_log; approvals; organizational_memory; projects.

Writes: Staff-action rows (Seat 52). Account inventory without secrets (Seat 53). decision_log home (Seat 54)..

If Seat 53 Accounts and vendors changes One list with a named person, a renewal date, and a vault entry. A key an AI session or a chat has seen is changed before go-live. -> triggers Seats 47 Security, 38 CFO, 43 Partnerships and integrations, 27 Release and reliability -> impacts Part 3 Metric [30], [34], [37], [49].

## Seat 54 — Records keeper

Quadrant: Operations & Tech. Council: `@customers_ops`.

Needs: The decision log, the release record, the glossary, and where things live. Tools: project_exec.py role ops, read-only. Staff action log. Account list with no raw keys. Skill: `skill_growth_gtm_funnels.md`.

Reads: items; decision_log; approvals; organizational_memory; projects.

Writes: Staff-action rows (Seat 52). Account inventory without secrets (Seat 53). decision_log home (Seat 54)..

If Seat 54 Records keeper changes One home per thing. Pointers everywhere else. Old copies archived. -> triggers Seats 2 Chief of staff, 14 UX writer, 51 Support and customer success -> impacts Part 3 Metric [50], [27], [16].

## Outside the wheel

The inspector builds nothing. The inspector re-counts, samples, and is the only actor that may set `items.status` to Verified, and only at step 11 with `verified_by` of `inspector` or `@inspector`.
