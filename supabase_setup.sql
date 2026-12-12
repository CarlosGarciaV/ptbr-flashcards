-- ============================================================================
-- PT-BR Flashcards — Esquema de Sincronización Multidispositivo (Supabase)
-- Ejecuta este script una sola vez en el SQL Editor de tu proyecto Supabase.
-- ============================================================================

-- 1. Tabla de tarjetas y progreso SRS por usuario
create table if not exists public.ptbr_cards (
  user_id uuid not null references auth.users(id) on delete cascade,
  card_key text not null,
  front text not null,
  back text not null,
  tag text not null default 'general',
  srs jsonb not null default '{}'::jsonb,
  deleted boolean not null default false,
  updated_at bigint not null default 0,
  primary key (user_id, card_key)
);

create index if not exists idx_ptbr_cards_user_updated
  on public.ptbr_cards (user_id, updated_at desc);

alter table public.ptbr_cards enable row level security;

drop policy if exists "ptbr_cards_owner_all" on public.ptbr_cards;
create policy "ptbr_cards_owner_all"
  on public.ptbr_cards
  for all
  to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);

-- 2. Tabla de preferencias e historial de pronunciación por usuario
create table if not exists public.ptbr_profiles (
  user_id uuid primary key references auth.users(id) on delete cascade,
  prefs jsonb not null default '{}'::jsonb,
  updated_at bigint not null default 0
);

alter table public.ptbr_profiles enable row level security;

drop policy if exists "ptbr_profiles_owner_all" on public.ptbr_profiles;
create policy "ptbr_profiles_owner_all"
  on public.ptbr_profiles
  for all
  to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);

-- 3. Permisos explícitos de tabla para el rol autenticado de Supabase API
grant usage on schema public to anon, authenticated;
grant select, insert, update, delete on table public.ptbr_cards to authenticated;
grant select, insert, update, delete on table public.ptbr_profiles to authenticated;
