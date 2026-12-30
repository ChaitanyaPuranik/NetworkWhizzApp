-- When each user last searched for events, to limit repeat searches.
create table public.event_searches (
  user_id uuid primary key references auth.users (id) on delete cascade,
  searched_at timestamptz not null,
  -- Identifies the searches that were run; empty if the run did not finish.
  queries_key text not null default '',
  turn integer not null default 0
);

-- No policies: only the backend, with the secret key, reads or writes this.
alter table public.event_searches enable row level security;
revoke all on public.event_searches from anon, authenticated;
