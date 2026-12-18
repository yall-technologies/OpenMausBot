drop function if exists platform.promote(text, uuid);
revoke all on table knowledge.learned_notes from learner;
revoke all on table platform.reference_cards from learner;
revoke all on schema platform, knowledge from learner;
drop table if exists app_alpha.person_notes;
drop table if exists platform.reference_cards;
drop table if exists knowledge.learned_notes;
drop role if exists learner;
drop schema if exists knowledge cascade;
