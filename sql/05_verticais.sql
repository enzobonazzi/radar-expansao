-- Verticais atendidas pelo Radar, com a classe do CNAE de cada uma, e os critérios e pesos
-- do ranking. São os valores do prd.md (seções 2 e 5.3): mudou lá, muda aqui.
-- Idempotente: rodar de novo atualiza as linhas para os valores deste arquivo.

insert into silver.dim_vertical
    (vertical_id, nome, cnae_id, cnae_codigo, cnae_descricao, concorrencia_precisao, populacao_minima, observacao)
values
    ('farmacia', 'Rede de farmácias', 117471, '47.71-7',
     'Comércio varejista de produtos farmacêuticos para uso humano e veterinário', 'exata', 50000,
     'A contagem não distingue loja de rede de loja independente.'),
    ('academia', 'Rede de academias', 117856, '93.13-1',
     'Atividades de condicionamento físico', 'exata', 100000,
     'A classe junta estúdios pequenos e redes grandes.'),
    ('alimentacao', 'Franquia de alimentação', 117551, '56.11-2',
     'Restaurantes e outros estabelecimentos de serviços de alimentação e bebidas', 'exata', 50000,
     'A classe inclui restaurantes, lanchonetes e bares.'),
    ('idiomas', 'Escolas de idiomas', 117808, '85.93-7',
     'Ensino de idiomas', 'exata', 100000,
     null),
    ('odontologia', 'Rede de clínicas odontológicas', 117818, '86.30-5',
     'Atividades de atenção ambulatorial executadas por médicos e odontólogos', 'aproximada', 50000,
     'Medida aproximada: a classe junta consultórios médicos e odontológicos.'),
    ('petshop', 'Rede de pet shops', 117713, '75.00-1',
     'Atividades veterinárias', 'aproximada', 50000,
     'Medida aproximada: o IBGE não separa pet shops. A classe mede clínicas veterinárias.')
on conflict (vertical_id) do update set
    nome = excluded.nome,
    cnae_id = excluded.cnae_id,
    cnae_codigo = excluded.cnae_codigo,
    cnae_descricao = excluded.cnae_descricao,
    concorrencia_precisao = excluded.concorrencia_precisao,
    populacao_minima = excluded.populacao_minima,
    observacao = excluded.observacao;

insert into gold.criterios_vertical (vertical_id, criterio, peso_pct, sentido, justificativa)
values
    ('farmacia', 'populacao', 30, 'maior_melhor', 'Remédio é necessidade básica e a margem é apertada: o resultado vem do volume de clientes.'),
    ('farmacia', 'renda', 15, 'maior_melhor', 'Evita cidades sem poder de compra, sem premiar as mais ricas.'),
    ('farmacia', 'crescimento_estrutural', 15, 'maior_melhor', 'Cidade que cresce há mais de uma década cria demanda nova de forma consistente.'),
    ('farmacia', 'crescimento_recente', 15, 'maior_melhor', 'Moradores novos ainda não têm farmácia de costume.'),
    ('farmacia', 'concorrencia', 25, 'menor_melhor', 'O setor é saturado: menos farmácias por habitante significa mais espaço.'),

    ('academia', 'populacao', 20, 'maior_melhor', 'O mercado precisa ter tamanho para sustentar a unidade.'),
    ('academia', 'renda', 30, 'maior_melhor', 'Mensalidade é gasto opcional e o primeiro a ser cortado: depende de renda.'),
    ('academia', 'crescimento_estrutural', 10, 'maior_melhor', 'Confirma que o crescimento da cidade não é passageiro.'),
    ('academia', 'crescimento_recente', 15, 'maior_melhor', 'Moradores novos procuram academia perto de casa.'),
    ('academia', 'concorrencia', 25, 'menor_melhor', 'O setor cresce rápido: cidades com poucas academias por habitante têm mais espaço.'),

    ('alimentacao', 'populacao', 30, 'maior_melhor', 'Alimentação fora de casa depende de fluxo de gente.'),
    ('alimentacao', 'renda', 25, 'maior_melhor', 'Comer fora depende de renda disponível.'),
    ('alimentacao', 'crescimento_estrutural', 10, 'maior_melhor', 'Confirma que o crescimento da cidade não é passageiro.'),
    ('alimentacao', 'crescimento_recente', 15, 'maior_melhor', 'Moradores novos formam hábitos de consumo novos.'),
    ('alimentacao', 'concorrencia', 20, 'menor_melhor', 'Há restaurante em quase toda cidade e a classe é ampla, então o critério pesa menos.'),

    ('idiomas', 'populacao', 20, 'maior_melhor', 'A escola precisa de público suficiente para formar turmas.'),
    ('idiomas', 'renda', 35, 'maior_melhor', 'Curso de idiomas é gasto de famílias com renda acima da média.'),
    ('idiomas', 'crescimento_estrutural', 10, 'maior_melhor', 'Confirma que o crescimento da cidade não é passageiro.'),
    ('idiomas', 'crescimento_recente', 10, 'maior_melhor', 'Famílias novas trazem alunos novos.'),
    ('idiomas', 'concorrencia', 25, 'menor_melhor', 'O dado é exato e separa bem as cidades: muitas não têm nenhuma escola.'),

    ('odontologia', 'populacao', 25, 'maior_melhor', 'A clínica precisa de volume de pacientes para ocupar a agenda.'),
    ('odontologia', 'renda', 30, 'maior_melhor', 'Tratamento particular depende de renda.'),
    ('odontologia', 'crescimento_estrutural', 10, 'maior_melhor', 'Confirma que o crescimento da cidade não é passageiro.'),
    ('odontologia', 'crescimento_recente', 15, 'maior_melhor', 'Moradores novos ainda não têm dentista de confiança.'),
    ('odontologia', 'concorrencia', 20, 'menor_melhor', 'Pesa menos porque a medida é aproximada: inclui consultórios médicos.'),

    ('petshop', 'populacao', 25, 'maior_melhor', 'Mais domicílios significam mais animais de estimação.'),
    ('petshop', 'renda', 30, 'maior_melhor', 'Gasto com animal de estimação é opcional e cresce com a renda.'),
    ('petshop', 'crescimento_estrutural', 10, 'maior_melhor', 'Confirma que o crescimento da cidade não é passageiro.'),
    ('petshop', 'crescimento_recente', 20, 'maior_melhor', 'Famílias novas na cidade são o principal público novo.'),
    ('petshop', 'concorrencia', 15, 'menor_melhor', 'Pesa menos porque a medida é aproximada: conta clínicas veterinárias, e não lojas.')
on conflict (vertical_id, criterio) do update set
    peso_pct = excluded.peso_pct,
    sentido = excluded.sentido,
    justificativa = excluded.justificativa;

-- Trava: os pesos de cada vertical precisam somar 100 e cobrir os cinco critérios.
do $$
declare
    problema text;
begin
    select string_agg(v.vertical_id || ' (soma ' || coalesce(sum_peso::text, '0') || ', ' || coalesce(qtd, 0) || ' critérios)', '; ')
      into problema
      from silver.dim_vertical v
      left join (select vertical_id, sum(peso_pct) as sum_peso, count(*) as qtd
                   from gold.criterios_vertical group by vertical_id) c using (vertical_id)
     where coalesce(sum_peso, 0) <> 100 or coalesce(qtd, 0) <> 5;
    if problema is not null then
        raise exception 'Pesos inconsistentes em gold.criterios_vertical: %', problema;
    end if;
end $$;
