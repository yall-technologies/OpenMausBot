drop function if exists audit.verify(text);
drop function if exists audit.append(text, text, text, text, jsonb);
drop table if exists audit.ledger;
drop function if exists audit.refuse();
drop schema if exists audit cascade;
drop role if exists service_role;
drop role if exists authenticated;
