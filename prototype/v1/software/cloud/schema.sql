-- One installation. A new snapshot replaces the previous one.
create table public.uwb_live (
  id smallint primary key default 1 check (id = 1),
  updated_at timestamptz not null default clock_timestamp(),
  snapshot jsonb not null check (jsonb_typeof(snapshot) = 'object'
    and snapshot ? 'anchors' and snapshot ? 'tags'
    and octet_length(snapshot::text) <= 32768)
);
alter table public.uwb_live enable row level security;
revoke all on public.uwb_live from public, anon, authenticated;
grant select, insert, update on public.uwb_live to authenticated;
create policy uwb_read on public.uwb_live for select to authenticated
using ((select auth.jwt())->'app_metadata'->>'uwb_role' in ('gateway','viewer'));
create policy uwb_insert on public.uwb_live for insert to authenticated
with check ((select auth.jwt())->'app_metadata'->>'uwb_role' = 'gateway');
create policy uwb_update on public.uwb_live for update to authenticated
using ((select auth.jwt())->'app_metadata'->>'uwb_role' = 'gateway')
with check ((select auth.jwt())->'app_metadata'->>'uwb_role' = 'gateway');

create schema if not exists uwb_private;
revoke all on schema uwb_private from public, anon, authenticated;
create function uwb_private.stamp_snapshot() returns trigger
language plpgsql security invoker set search_path = '' as $$
begin
  new.updated_at := clock_timestamp();
  return new;
end;
$$;
revoke all on function uwb_private.stamp_snapshot() from public, anon, authenticated;
create trigger stamp_snapshot before insert or update on public.uwb_live
for each row execute function uwb_private.stamp_snapshot();
alter publication supabase_realtime add table public.uwb_live;

-- A single-use enrollment digest. Only the hosted function can read and consume it.
create table public.uwb_enrollment (
  digest text primary key check (length(digest)=64),
  expires_at timestamptz not null default (now()+interval '1 hour')
);
alter table public.uwb_enrollment enable row level security;
revoke all on public.uwb_enrollment from public, anon, authenticated;
grant select,delete on public.uwb_enrollment to service_role;
create policy enrollment_service_only on public.uwb_enrollment to service_role
using (true) with check (true);
