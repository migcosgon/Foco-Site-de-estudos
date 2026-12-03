create table if not exists public.perfis (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null unique references auth.users (id) on delete cascade,
    nome text not null check (char_length(btrim(nome)) between 2 and 80),
    criado_em timestamptz not null default now()
);

create table if not exists public.materias (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users (id) on delete cascade,
    nome text not null check (char_length(btrim(nome)) between 2 and 60),
    descricao text not null default '' check (char_length(descricao) <= 240),
    criado_em timestamptz not null default now(),
    constraint materias_profile_fk
        foreign key (user_id) references public.perfis (user_id) on delete cascade,
    constraint materias_id_user_id_unique unique (id, user_id),
    constraint materias_user_nome_unique unique (user_id, nome)
);

create table if not exists public.tarefas (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users (id) on delete cascade,
    materia_id uuid not null,
    titulo text not null check (char_length(btrim(titulo)) between 3 and 100),
    descricao text not null default '' check (char_length(descricao) <= 500),
    status text not null default 'Pendente'
        check (status in ('Pendente', 'Em andamento', 'Concluída')),
    data_limite date,
    criado_em timestamptz not null default now(),
    atualizado_em timestamptz not null default now(),
    constraint tarefas_profile_fk
        foreign key (user_id) references public.perfis (user_id) on delete cascade,
    constraint tarefas_materia_do_mesmo_usuario_fk
        foreign key (materia_id, user_id)
        references public.materias (id, user_id)
        on delete cascade
);

create index if not exists materias_user_id_idx on public.materias (user_id);
create index if not exists tarefas_user_id_criado_em_idx
    on public.tarefas (user_id, criado_em desc);

alter table public.perfis enable row level security;
alter table public.materias enable row level security;
alter table public.tarefas enable row level security;

drop policy if exists perfis_select_proprio on public.perfis;
create policy perfis_select_proprio on public.perfis
    for select to authenticated using ((select auth.uid()) = user_id);
drop policy if exists perfis_insert_proprio on public.perfis;
create policy perfis_insert_proprio on public.perfis
    for insert to authenticated with check ((select auth.uid()) = user_id);
drop policy if exists perfis_update_proprio on public.perfis;
create policy perfis_update_proprio on public.perfis
    for update to authenticated
    using ((select auth.uid()) = user_id)
    with check ((select auth.uid()) = user_id);
drop policy if exists perfis_delete_proprio on public.perfis;
create policy perfis_delete_proprio on public.perfis
    for delete to authenticated using ((select auth.uid()) = user_id);

drop policy if exists materias_select_proprias on public.materias;
create policy materias_select_proprias on public.materias
    for select to authenticated using ((select auth.uid()) = user_id);
drop policy if exists materias_insert_proprias on public.materias;
create policy materias_insert_proprias on public.materias
    for insert to authenticated with check ((select auth.uid()) = user_id);
drop policy if exists materias_update_proprias on public.materias;
create policy materias_update_proprias on public.materias
    for update to authenticated
    using ((select auth.uid()) = user_id)
    with check ((select auth.uid()) = user_id);
drop policy if exists materias_delete_proprias on public.materias;
create policy materias_delete_proprias on public.materias
    for delete to authenticated using ((select auth.uid()) = user_id);

drop policy if exists tarefas_select_proprias on public.tarefas;
create policy tarefas_select_proprias on public.tarefas
    for select to authenticated using ((select auth.uid()) = user_id);
drop policy if exists tarefas_insert_proprias on public.tarefas;
create policy tarefas_insert_proprias on public.tarefas
    for insert to authenticated with check ((select auth.uid()) = user_id);
drop policy if exists tarefas_update_proprias on public.tarefas;
create policy tarefas_update_proprias on public.tarefas
    for update to authenticated
    using ((select auth.uid()) = user_id)
    with check ((select auth.uid()) = user_id);
drop policy if exists tarefas_delete_proprias on public.tarefas;
create policy tarefas_delete_proprias on public.tarefas
    for delete to authenticated using ((select auth.uid()) = user_id);

revoke all on table public.perfis, public.materias, public.tarefas from anon, public;
grant select, insert, update, delete on table public.perfis, public.materias, public.tarefas
    to authenticated;
