set lock_timeout = '5s';

alter table studio.events set schema memory;
create view studio.events as select * from memory.events;

create table if not exists studio."abuse_reports" (
  "id" text primary key,
  "target" text,
  "body" text,
  "state" text,
  "appeal" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."agent_cursor" (
  "bot" text primary key,
  "last_seq" integer,
  "updated_at" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."alerts" (
  "id" text primary key,
  "kind" text,
  "body" text,
  "at" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."approvals" (
  "id" text primary key,
  "change" text,
  "owner_words_or_link" text,
  "at" text,
  "backup" text,
  "undo_tried" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."attorney_list" (
  "question" text,
  "cited_rule" text,
  "item" text,
  "answer" text,
  "at" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."audits" (
  "id" text primary key,
  "workspace" text,
  "started_by" text,
  "trigger" text,
  "state" text,
  "cause_id" text,
  "report_path" text,
  "started_at" text,
  "ended_at" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."briefs" (
  "id" text primary key,
  "item_id" text,
  "returned_ids" text,
  "intent_missing" text,
  "body" text,
  "model" text,
  "owner_words" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."checks" (
  "id" text primary key,
  "milestone" text,
  "kind" text,
  "raised_by" text,
  "claim" text,
  "test_file" text,
  "command" text,
  "sha256" text,
  "seen_red_at" text,
  "ever_failed_on_build" integer,
  "last_result" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."complaints" (
  "id" text primary key,
  "first_message_id" text,
  "words" text,
  "about" text,
  "times_said" integer,
  "last_said_at" text,
  "status" text,
  "improvement_id" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."conduct_events" (
  "id" text primary key,
  "e_code" text,
  "bot" text,
  "job" text,
  "what_next" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."context_packs" (
  "id" text primary key,
  "message_id" text,
  "bot" text,
  "built_at" text,
  "entry_ids" text,
  "tokens" integer,
  "path" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."corrections_log" (
  "id" text primary key,
  "ledger_id" text,
  "hits_found" integer,
  "hits_fixed" integer,
  "case_id" text,
  "closed_at" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."cost_watch" (
  "id" text primary key,
  "order_id" text,
  "renewal" text,
  "confirmed" integer,
  tenant_id text,
  app_slug text
);
create table if not exists studio."council_names" (
  "name" text primary key,
  tenant_id text,
  app_slug text
);
create table if not exists studio."coverage_gaps" (
  "id" text primary key,
  "workspace" text,
  "council" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."customers" (
  "id" text primary key,
  "name" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."dead_letters" (
  "event_id" text primary key,
  "reason" text,
  "exit_code" integer,
  "recorded_at" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."debate_effects" (
  "id" text primary key,
  "council" text,
  "task_kind" text,
  "changed" integer,
  "survived" integer,
  "proved_right" integer,
  tenant_id text,
  app_slug text
);
create table if not exists studio."debate_positions" (
  "turn_id" text,
  "council" text,
  "seat" text,
  "stage1_position" text,
  "stage3_position" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."decision_log" (
  "id" text primary key,
  "question" text,
  "options_json" text,
  "seats_for" text,
  "seats_against" text,
  "chain" text,
  "decision" text,
  "reasons_for_no" text,
  "owner_seat" text,
  "can_undo" text,
  "governs" text,
  "logged_at" text,
  "logged_after_work" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."desk_filings" (
  "id" text primary key,
  "council" text,
  "kind" text,
  "body" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."desk_ledger" (
  "council" text,
  "node_id" text,
  "kind" text,
  "body" text,
  "updated_at" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."doc_versions" (
  "path" text primary key,
  "sha256" text,
  "seen_at" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."duplicates" (
  "copy_path" text primary key,
  "should_use" text,
  "status" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."eval_cases" (
  "id" text primary key,
  "born_from" text,
  "role" text,
  "file" text,
  "sha256" text,
  "held_out" integer,
  "retired_at" text,
  "retired_by" text,
  "retired_reason" text,
  "created_at" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."eval_runs" (
  "id" text primary key,
  "suite" text,
  "git_sha" text,
  "passed" integer,
  "total" integer,
  "output_path" text,
  "created_at" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."extract_log" (
  "id" text primary key,
  "message_id" text,
  "outcome" text,
  "logged_at" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."failure_taxonomy" (
  "cause" text primary key,
  "meaning" text,
  "added_at" text,
  "first_example" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."gate_runs" (
  "id" text primary key,
  "milestone" text,
  "attempt" integer,
  "command" text,
  "exit_code" integer,
  "output_path" text,
  "failure_signature" text,
  "diff_sha256" text,
  "commit_sha" text,
  "created_at" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."grounding_log" (
  "id" text primary key,
  "pack_id" text,
  "replied_at" text,
  "result" text,
  "failed_check" text,
  "asked_question" integer,
  tenant_id text,
  app_slug text
);
create table if not exists studio."guards" (
  "name" text primary key,
  "where_set" text,
  "state" text,
  "last_wrong_move_test" text,
  "result" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."idea_lookups" (
  "id" text primary key,
  "asked_at" text,
  "message_id" text,
  "query" text,
  "hits_json" text,
  "answer_kind" text,
  "plugged_back" integer,
  "was_miss" integer,
  tenant_id text,
  app_slug text
);
create table if not exists studio."idea_meta" (
  "ref" text primary key,
  "shelf" text,
  "title" text,
  "body" text,
  "tags" text,
  "first_said_at" text,
  "state" text,
  "replug" text,
  "source_file" text,
  "why" text,
  "file" text,
  "step" text,
  "link" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."idea_work" (
  "id" text primary key,
  "idea_id" text,
  "phase" text,
  "title" text,
  "state" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."improvements" (
  "id" text primary key,
  "root_cause_id" text,
  "complaint_id" text,
  "kind" text,
  "target_path" text,
  "diff_path" text,
  "case_id" text,
  "proposer" text,
  "reviewer" text,
  "status" text,
  "run_before" text,
  "run_after" text,
  "commit_sha" text,
  "trial_started_at" text,
  "decided_at" text,
  "reason" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."inbound_bodies" (
  "id" text primary key,
  "source" text,
  "kind" text,
  "received_at" text,
  "payload" text,
  "pulled_at" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."inbound_events" (
  "id" text primary key,
  tenant_id text,
  app_slug text
);
create table if not exists studio."inbox_items" (
  "id" text primary key,
  "kind" text,
  "text" text,
  "embedding" bytea,
  "workspace" text,
  "component" text,
  "status" text,
  "source_message_ids" text,
  "proof_kind" text,
  "proof_ref" text,
  "proof_by" text,
  "worker" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."inbox_raw" (
  "message_id" text primary key,
  "text" text,
  "created_at" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."incidents" (
  "id" text primary key,
  "cause" text,
  "check_ref" text,
  "closed_at" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."intake_messages" (
  "id" text primary key,
  "body" text,
  "sent_at" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."journal" (
  "id" text primary key,
  "stream" text,
  "stream_seq" integer,
  "kind" text,
  "payload" text,
  "occurred_at" text,
  "sent_at" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."journey_grid" (
  "workspace" text,
  "journey" text,
  "role" text,
  "principle" text,
  "grade" text,
  "proof_ref" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."key_registry" (
  "id" text primary key,
  "proves_as" text,
  "proved_at" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."kpi_values" (
  "node_id" text,
  "as_of" text,
  "value" text,
  "colour" text,
  "source_ref" text,
  "capability_id" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."ledger_sources" (
  "ledger_id" text,
  "message_id" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."loop_cursors" (
  "loop_id" text primary key,
  "item_id" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."loop_runs" (
  "id" text primary key,
  "loop_id" text,
  "started_at" text,
  "seconds" double precision,
  "result" text,
  "exit_code" integer,
  "output_path" text,
  "item_id" text,
  "tokens" integer,
  tenant_id text,
  app_slug text
);
create table if not exists studio."loops" (
  "id" text primary key,
  "item_id" text,
  "state" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."memory_reviews" (
  "id" text primary key,
  "body" text,
  "owner" text,
  "review_by" text,
  "rechecked_at" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."milestones" (
  "id" text primary key,
  "workspace" text,
  "seq" integer,
  "title" text,
  "state" text,
  "attempt" integer,
  "plan" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."mined_moments" (
  "id" text primary key,
  "turn_id" text,
  "trigger" text,
  "original_turn_id" text,
  "quote" text,
  "cause" text,
  "family_of" text,
  "ledger_id" text,
  "case_id" text,
  "mined_at" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."model_calls" (
  "id" text primary key,
  "tenant_id" text,
  "app_slug" text,
  "cost_cents" integer
);
create table if not exists studio."money_decisions" (
  "id" text primary key,
  "amount" integer,
  "decided_by" text,
  "logged_at" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."money_rows" (
  "id" text primary key,
  "label" text,
  "amount_cents" integer,
  tenant_id text,
  app_slug text
);
create table if not exists studio."omb_sends" (
  "send_id" text primary key,
  "thread_id" text,
  "exit_code" integer,
  "stderr" text,
  "finished_at" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."open_failures" (
  "failure_kind" text,
  "failure_ref" text,
  "workspace" text,
  "item_id" text,
  "milestone_id" text,
  "role" text,
  "worktree" text,
  "event_id" text,
  "text" text,
  "created_at" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."organizational_memory" (
  "id" text primary key,
  "kind" text,
  "title" text,
  "body" text,
  "workspace" text,
  "role" text,
  "task_kind" text,
  "source_ref" text,
  "trust" text,
  "embedding" bytea,
  "embedding_model" text,
  "embedding_dim" integer,
  "uses" integer,
  "last_used" text,
  "created_at" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."outbound_log" (
  "id" text primary key,
  "payload_hash" text,
  "size" integer,
  "model" text,
  "result" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."owner_claims" (
  "piece_id" text,
  "claim" text,
  "checked_against" text,
  "result" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."owner_defaults" (
  "piece_id" text primary key,
  "question" text,
  "choice" text,
  "why" text,
  "undoable" integer,
  "change_word" text,
  "state" text,
  "ledger_id" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."owner_examples" (
  "id" text primary key,
  "name" text,
  "example" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."owner_ledger" (
  "id" text primary key,
  "topic" text,
  "statement" text,
  "quote" text,
  "source_message" text,
  "kind" text,
  "said_at" text,
  "logged_at" text,
  "valid_to" text,
  "superseded_by" text,
  "core" integer,
  tenant_id text,
  app_slug text
);
create table if not exists studio."owner_term_targets" (
  "heard" text,
  "target" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."owner_terms" (
  "heard" text primary key,
  "means" text,
  "state" text,
  "term" text,
  "heard_as" text,
  "meaning" text,
  "ledger_id" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."owner_verdicts" (
  "id" text primary key,
  "message_id" text,
  "target_kind" text,
  "target_id" text,
  "verdict" text,
  "source" text,
  "words" text,
  "created_at" text,
  "counted" integer,
  tenant_id text,
  app_slug text
);
create table if not exists studio."owner_waiting" (
  "id" text primary key,
  "needed_by" text,
  "created_at" text,
  "recommendation" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."pair_log" (
  "id" text primary key,
  "old_id" text,
  "new_id" text,
  "label" text,
  "asked" integer,
  tenant_id text,
  app_slug text
);
create table if not exists studio."parked_log" (
  "id" text primary key,
  "idea_id" text,
  "action" text,
  "at" text,
  "detail" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."playbooks" (
  "signature" text primary key,
  "detect" text,
  "fix_steps" text,
  "root_cause" text,
  "standard_change" text,
  "uses" integer,
  "last_used" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."procedures" (
  "kind" text,
  "version" integer,
  "steps_json" text,
  "updated_at" text,
  "stress_tested" integer,
  tenant_id text,
  app_slug text
);
create table if not exists studio."progress_marks" (
  "id" text primary key,
  "item_id" text,
  "kind" text,
  "body" text,
  "marked_at" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."project_sheet" (
  "workspace" text primary key,
  "goal" text,
  "users_roles" text,
  "done_when" text,
  "using" text,
  "fixed_rules_json" text,
  "owner_wishes" text,
  "money_limits" text,
  "release_rule" text,
  "proof_accounts_json" text,
  "switched_off_json" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."questions_asked" (
  "id" text primary key,
  "text" text,
  "embedding" bytea,
  "asked_at" text,
  "answer_message_id" text,
  "answer" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."read_cache" (
  "key" text primary key,
  "body" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."reaudit_triggers" (
  "id" text primary key,
  "name" text,
  "detail" text,
  "created_at" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."recall_log" (
  "id" text primary key,
  "event_id" text,
  "query" text,
  "returned_ids" text,
  "used_ids" text,
  "outcome" text,
  "judged_at" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."replay_queue" (
  "id" text primary key,
  "failure_ref" text,
  "change_json" text,
  "created_at" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."replays" (
  "id" text primary key,
  "failure_ref" text,
  "changed" text,
  "before_result" text,
  "after_result" text,
  "worktree" text,
  "created_at" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."reply_claims" (
  "message_id" text primary key,
  "bot" text,
  "claimed_at" text,
  "state" text,
  "reply_id" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."reviews" (
  "id" text primary key,
  "milestone" text,
  "attempt" integer,
  "reviewer" text,
  "worker" text,
  "verdict" text,
  "seat" integer,
  "reasons_json" text,
  "created_at" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."root_causes" (
  "id" text primary key,
  "failure_kind" text,
  "failure_ref" text,
  "workspace" text,
  "role" text,
  "tag" text,
  "method" text,
  "evidence_json" text,
  "created_at" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."route_log" (
  "id" text primary key,
  "event_id" text,
  "decided_at" text,
  "label_json" text,
  "overrides_json" text,
  "candidates_json" text,
  "picked" text,
  "rule" text,
  "level" integer,
  "outcome" text,
  "seconds" double precision,
  "cost" double precision,
  tenant_id text,
  app_slug text
);
create table if not exists studio."routes" (
  "task_kind" text,
  "size" text,
  "risk" text,
  "model" text,
  "n" integer,
  "passed_first_time" integer,
  "median_seconds" double precision,
  "cost_per_task" double precision,
  "source" text,
  "last_updated" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."rules_registry" (
  "id" text primary key,
  "file" text,
  "locator" text,
  "kind" text,
  "text" text,
  "source_ledger_id" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."shadow_runs" (
  "id" text primary key,
  "improvement_id" text,
  "message_id" text,
  "live_result" text,
  "shadow_result" text,
  "shadow_turn_id" text,
  "ran_at" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."signin_failures" (
  "id" text primary key,
  "account" text,
  "at" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."spec_rows" (
  "id" text primary key,
  "piece" text,
  "body" text,
  "source_line" integer,
  "valid_to" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."stage_roles" (
  "specialist" text primary key,
  "role" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."stage_sources" (
  "specialist" text primary key,
  "connected" integer,
  tenant_id text,
  app_slug text
);
create table if not exists studio."state_facts" (
  "key" text primary key,
  "value" text,
  "checked_at" text,
  "checked_by" text,
  "ttl_seconds" integer,
  tenant_id text,
  app_slug text
);
create table if not exists studio."step_runs" (
  "id" text primary key,
  "workspace" text,
  "item_id" text,
  "step" integer,
  "status" text,
  "proof_ref" text,
  "signed_by" text,
  "started_at" text,
  "ended_at" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."system_controls" (
  "key" text primary key,
  "value" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."trace_spans" (
  "id" text primary key,
  "correlation_id" text,
  "kind" text,
  "ref" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."trade_cards" (
  "trade" text primary key,
  "asked_at" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."trade_cases" (
  "id" integer primary key,
  "trade" text,
  "situation" text,
  "right_answer" text,
  "why" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."trade_facts" (
  "id" integer primary key,
  "trade" text,
  "claim" text,
  "source" text,
  "date_read" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."transactions" (
  "id" text primary key,
  "kind" text,
  "amount_cents" integer,
  tenant_id text,
  app_slug text
);
create table if not exists studio."transcript_turns" (
  "id" text primary key,
  "thread_id" text,
  "call_id" text,
  "speaker" text,
  "to_bot" text,
  "text" text,
  "text_corrected" text,
  "spoken" integer,
  "audio_path" text,
  "said_at" text,
  "source_id" text,
  "delivered" text,
  tenant_id text,
  app_slug text
);
create table if not exists studio."turn_stages" (
  "turn_id" text,
  "stage" integer,
  "seat" text,
  "model" text,
  "substitute_for" text,
  "output" text,
  "state" text,
  "tries" integer,
  tenant_id text,
  app_slug text
);
create table if not exists studio."workspaces" (
  "slug" text primary key,
  "title" text,
  "summary" text,
  "embedding" bytea,
  "path" text,
  "branch" text,
  "state" text,
  "verified_at" text,
  "deadline" text,
  "created_at" text,
  tenant_id text,
  app_slug text
);

create function studio.ledger_feed() returns trigger
language plpgsql as $$
begin
  perform audit.append('owner', tg_table_name, 'studio', coalesce(new.id::text, 'row'), to_jsonb(new));
  return new;
end $$;

create trigger owner_ledger_ledger after insert on studio."owner_ledger" for each row execute function studio.ledger_feed();
create trigger decision_log_ledger after insert on studio."decision_log" for each row execute function studio.ledger_feed();
create trigger approvals_ledger after insert on studio."approvals" for each row execute function studio.ledger_feed();
create trigger reviews_ledger after insert on studio."reviews" for each row execute function studio.ledger_feed();
create trigger parked_log_ledger after insert on studio."parked_log" for each row execute function studio.ledger_feed();

create view memory.organizational_memory as
  select id, body, owner, source from memory.items;
create view memory.playbooks as
  select id, body, owner from memory.items where kind = 'playbook';
create function studio.idea_lookup(q text) returns setof text
language sql stable as $$
  select body from memory.items
  where valid_to is null and position(lower(q) in lower(coalesce(body, ''))) > 0
$$;
create function studio.queue_metrics(qname text)
returns table(depth int, oldest_seconds double precision, dead int)
language sql stable as $$
  select count(*)::int,
         coalesce(extract(epoch from (clock_timestamp() - min(enqueued_at))), 0),
         (select count(*)::int from studio.jobs j2 where j2.queue = qname || '_dead')
  from studio.jobs
  where queue = qname and archived_at is null and queue not like '%\_dead' escape '\'
$$;
create function studio.enqueue_only(qname text, job uuid) returns void
language sql as $$
  insert into studio.jobs (id, queue, payload, visible_at, enqueued_at)
  values (job, qname, '{}', clock_timestamp(), clock_timestamp())
$$;
create function platform.fill_classes() returns int
language plpgsql as $$
declare
  n int;
begin
  insert into platform.data_classes (schema_name, table_name, class)
  select ns.nspname, c.relname, 'private'
  from pg_class c
  join pg_namespace ns on ns.oid = c.relnamespace
  where ns.nspname like 'app_%' and c.relkind = 'r'
    and not exists (
      select 1 from platform.data_classes d
      where d.schema_name = ns.nspname and d.table_name = c.relname
    );
  get diagnostics n = row_count;
  return n;
end $$;
create table if not exists council.seats (
  seat int primary key,
  model text not null
);
insert into council.seats (seat, model) values
  (1, 'deepseek-v4.1-flash:1214'),
  (2, 'kimi-k3.1-pro'),
  (3, 'minimax-m3.1-flash'),
  (4, 'glm-5.4')
on conflict do nothing;
create table platform.value_kinds (name text primary key);
insert into platform.value_kinds (name) values ('person'), ('barn'), ('business');
create table platform.labeled (
  id uuid primary key default gen_random_uuid(),
  kind text not null references platform.value_kinds(name)
);
do $$
declare
  rec record;
begin
  for rec in
    select n.nspname, c.relname
    from pg_class c
    join pg_namespace n on n.oid = c.relnamespace
    where n.nspname in ('studio', 'platform', 'audit', 'memory', 'wheel')
      and c.relkind = 'r' and not c.relrowsecurity
  loop
    execute format('alter table %I.%I enable row level security', rec.nspname, rec.relname);
    execute format('create policy owner_reads on %I.%I using (true)', rec.nspname, rec.relname);
  end loop;
end $$;

