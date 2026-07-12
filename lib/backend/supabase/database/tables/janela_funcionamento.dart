import '../database.dart';

class JanelaFuncionamentoTable extends SupabaseTable<JanelaFuncionamentoRow> {
  @override
  String get tableName => 'janela_funcionamento';

  @override
  JanelaFuncionamentoRow createRow(Map<String, dynamic> data) =>
      JanelaFuncionamentoRow(data);
}

class JanelaFuncionamentoRow extends SupabaseDataRow {
  JanelaFuncionamentoRow(Map<String, dynamic> data) : super(data);

  @override
  SupabaseTable get table => JanelaFuncionamentoTable();

  int? get id => getField<int>('id');
  set id(int? value) => setField<int>('id', value);

  List<int> get diasSemana => getListField<int>('dias_semana');
  set diasSemana(List<int>? value) => setListField<int>('dias_semana', value);

  PostgresTime get horaAbertura => getField<PostgresTime>('hora_abertura')!;
  set horaAbertura(PostgresTime value) =>
      setField<PostgresTime>('hora_abertura', value);

  PostgresTime get horaFechamento => getField<PostgresTime>('hora_fechamento')!;
  set horaFechamento(PostgresTime value) =>
      setField<PostgresTime>('hora_fechamento', value);
}
