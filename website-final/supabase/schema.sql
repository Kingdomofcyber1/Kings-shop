-- Run only in Ali's own Supabase project. RLS on everywhere; service key server-only.
create table if not exists public.customers (
  id uuid primary key default gen_random_uuid(),
  customer_code text generated always as ('KS-' || telegram_id::text) stored unique,
  telegram_id bigint not null unique,
  username text, first_name text, language text check (language in ('ar','en')),
  device_id text, created_at timestamptz not null default now(), last_seen_at timestamptz not null default now()
);
create table if not exists public.customer_events (
  id bigint generated always as identity primary key,
  customer_id uuid references public.customers(id) on delete cascade,
  kind text not null check (kind in ('login','favorite','order_click','restock','abuse_block')),
  product_id text, created_at timestamptz not null default now()
);
create table if not exists public.abuse_counters (
  bucket text primary key, count int not null default 0, window_start timestamptz not null default now(), blocked_until timestamptz
);
alter table public.customers enable row level security;
alter table public.customer_events enable row level security;
alter table public.abuse_counters enable row level security;
-- No anon policies: browser cannot read customers. Node/Edge Function with service key verifies Telegram hash first.
create index if not exists customer_events_customer_idx on public.customer_events(customer_id, created_at desc);
