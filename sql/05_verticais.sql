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

-- O que o momento econômico significa para cada ramo. É texto de leitura para a tela:
-- não entra em nenhum cálculo.
update silver.dim_vertical v set leitura_momento = t.leitura
  from (values
    ('farmacia', 'Remédio é necessidade básica, então a procura resiste a juros altos. A inflação pesa mais, porque aperta uma margem que já é pequena.'),
    ('academia', 'Equipamento de academia costuma ser importado: o dólar pesa no custo de montar a unidade. Mensalidade é gasto opcional, e inflação alta tira alunos.'),
    ('alimentacao', 'A inflação pesa dos dois lados: encarece os insumos e reduz as refeições fora de casa. Os juros pesam no custo de montar a cozinha.'),
    ('idiomas', 'Curso de idiomas é gasto opcional e de longo prazo: inflação alta adia matrículas. O dólar pesa pouco, e os juros pesam na obra da escola.'),
    ('odontologia', 'Cadeiras e aparelhos costumam ser importados: o dólar pesa no custo da clínica. Tratamento particular é parcelado, e juros altos encarecem a parcela.'),
    ('petshop', 'Parte das rações e dos medicamentos acompanha o dólar. O gasto com animal de estimação é opcional e sente a inflação alta.')
  ) as t (vertical_id, leitura)
 where v.vertical_id = t.vertical_id;

insert into gold.criterios_vertical (vertical_id, criterio, peso_pct, sentido, justificativa)
values
    ('farmacia', 'populacao', 30, 'maior_melhor', 'Remédio é necessidade básica e a margem é apertada: o resultado vem do volume de clientes.'),
    ('farmacia', 'renda', 5, 'maior_melhor', 'Remédio se compra com qualquer renda. O critério só afasta cidades sem poder de compra.'),
    ('farmacia', 'crescimento_estrutural', 15, 'maior_melhor', 'Cidade que cresce há mais de uma década cria demanda nova de forma consistente.'),
    ('farmacia', 'crescimento_recente', 15, 'maior_melhor', 'Moradores novos ainda não têm farmácia de costume.'),
    ('farmacia', 'estabilidade_economica', 10, 'menor_melhor', 'Cidade com economia que oscila muito depende de um setor só, e o contrato de aluguel é longo.'),
    ('farmacia', 'concorrencia', 20, 'menor_melhor', 'O setor é saturado: menos farmácias por habitante significa mais espaço.'),
    ('farmacia', 'ritmo_abertura', 5, 'menor_melhor', 'Muitas aberturas recentes indicam corrida de concorrentes. Pesa pouco porque também podem indicar mercado aquecido.'),

    ('academia', 'populacao', 15, 'maior_melhor', 'O mercado precisa ter tamanho para sustentar a unidade.'),
    ('academia', 'renda', 25, 'maior_melhor', 'Mensalidade é gasto opcional e o primeiro a ser cortado: depende de renda.'),
    ('academia', 'crescimento_estrutural', 10, 'maior_melhor', 'Confirma que o crescimento da cidade não é passageiro.'),
    ('academia', 'crescimento_recente', 15, 'maior_melhor', 'Moradores novos procuram academia perto de casa.'),
    ('academia', 'estabilidade_economica', 10, 'menor_melhor', 'Cidade com economia que oscila muito depende de um setor só, e o contrato de aluguel é longo.'),
    ('academia', 'concorrencia', 20, 'menor_melhor', 'Cidades com poucas academias por habitante têm mais espaço.'),
    ('academia', 'ritmo_abertura', 5, 'menor_melhor', 'Muitas aberturas recentes indicam corrida de concorrentes. Pesa pouco porque também podem indicar mercado aquecido.'),

    ('alimentacao', 'populacao', 25, 'maior_melhor', 'Alimentação fora de casa depende de fluxo de gente.'),
    ('alimentacao', 'renda', 20, 'maior_melhor', 'Comer fora depende de renda disponível.'),
    ('alimentacao', 'crescimento_estrutural', 10, 'maior_melhor', 'Confirma que o crescimento da cidade não é passageiro.'),
    ('alimentacao', 'crescimento_recente', 15, 'maior_melhor', 'Moradores novos formam hábitos de consumo novos.'),
    ('alimentacao', 'estabilidade_economica', 10, 'menor_melhor', 'Cidade com economia que oscila muito depende de um setor só, e o contrato de aluguel é longo.'),
    ('alimentacao', 'concorrencia', 15, 'menor_melhor', 'Há restaurante em quase toda cidade e a classe é ampla, então o critério pesa menos.'),
    ('alimentacao', 'ritmo_abertura', 5, 'menor_melhor', 'Muitas aberturas recentes indicam corrida de concorrentes. Pesa pouco porque também podem indicar mercado aquecido.'),

    ('idiomas', 'populacao', 15, 'maior_melhor', 'A escola precisa de público suficiente para formar turmas.'),
    ('idiomas', 'renda', 30, 'maior_melhor', 'Curso de idiomas é gasto de famílias com renda acima da média.'),
    ('idiomas', 'crescimento_estrutural', 10, 'maior_melhor', 'Confirma que o crescimento da cidade não é passageiro.'),
    ('idiomas', 'crescimento_recente', 10, 'maior_melhor', 'Famílias novas trazem alunos novos.'),
    ('idiomas', 'estabilidade_economica', 10, 'menor_melhor', 'Cidade com economia que oscila muito depende de um setor só, e o contrato de aluguel é longo.'),
    ('idiomas', 'concorrencia', 20, 'menor_melhor', 'O dado é exato e separa bem as cidades: muitas não têm nenhuma escola.'),
    ('idiomas', 'ritmo_abertura', 5, 'menor_melhor', 'Muitas aberturas recentes indicam corrida de concorrentes. Pesa pouco porque também podem indicar mercado aquecido.'),

    ('odontologia', 'populacao', 20, 'maior_melhor', 'A clínica precisa de volume de pacientes para ocupar a agenda.'),
    ('odontologia', 'renda', 25, 'maior_melhor', 'Tratamento particular depende de renda.'),
    ('odontologia', 'crescimento_estrutural', 10, 'maior_melhor', 'Confirma que o crescimento da cidade não é passageiro.'),
    ('odontologia', 'crescimento_recente', 15, 'maior_melhor', 'Moradores novos ainda não têm dentista de confiança.'),
    ('odontologia', 'estabilidade_economica', 10, 'menor_melhor', 'Cidade com economia que oscila muito depende de um setor só, e o contrato de aluguel é longo.'),
    ('odontologia', 'concorrencia', 15, 'menor_melhor', 'Pesa menos porque a medida é aproximada: inclui consultórios médicos.'),
    ('odontologia', 'ritmo_abertura', 5, 'menor_melhor', 'Muitas aberturas recentes indicam corrida de concorrentes. Pesa pouco porque também podem indicar mercado aquecido.'),

    ('petshop', 'populacao', 20, 'maior_melhor', 'Mais domicílios significam mais animais de estimação.'),
    ('petshop', 'renda', 25, 'maior_melhor', 'Gasto com animal de estimação é opcional e cresce com a renda.'),
    ('petshop', 'crescimento_estrutural', 10, 'maior_melhor', 'Confirma que o crescimento da cidade não é passageiro.'),
    ('petshop', 'crescimento_recente', 20, 'maior_melhor', 'Famílias novas na cidade são o principal público novo.'),
    ('petshop', 'estabilidade_economica', 10, 'menor_melhor', 'Cidade com economia que oscila muito depende de um setor só, e o contrato de aluguel é longo.'),
    ('petshop', 'concorrencia', 10, 'menor_melhor', 'Pesa menos porque a medida é aproximada: conta clínicas veterinárias, e não lojas.'),
    ('petshop', 'ritmo_abertura', 5, 'menor_melhor', 'Muitas aberturas recentes indicam corrida de concorrentes. Pesa pouco porque também podem indicar mercado aquecido.')
on conflict (vertical_id, criterio) do update set
    peso_pct = excluded.peso_pct,
    sentido = excluded.sentido,
    justificativa = excluded.justificativa;

-- Trava: os pesos de cada vertical precisam somar 100 e cobrir os sete critérios.
-- sentido = 'menor_melhor' quer dizer que o valor menor recebe a nota maior.
do $$
declare
    problema text;
begin
    select string_agg(v.vertical_id || ' (soma ' || coalesce(sum_peso::text, '0') || ', ' || coalesce(qtd, 0) || ' critérios)', '; ')
      into problema
      from silver.dim_vertical v
      left join (select vertical_id, sum(peso_pct) as sum_peso, count(*) as qtd
                   from gold.criterios_vertical group by vertical_id) c using (vertical_id)
     where coalesce(sum_peso, 0) <> 100 or coalesce(qtd, 0) <> 7;
    if problema is not null then
        raise exception 'Pesos inconsistentes em gold.criterios_vertical: %', problema;
    end if;
end $$;
