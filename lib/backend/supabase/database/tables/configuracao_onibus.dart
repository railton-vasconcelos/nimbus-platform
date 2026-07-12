import '../database.dart';

class ConfiguracaoOnibusTable extends SupabaseTable<ConfiguracaoOnibusRow> {
  @override
  String get tableName => 'configuracao_onibus';

  @override
  ConfiguracaoOnibusRow createRow(Map<String, dynamic> data) =>
      ConfiguracaoOnibusRow(data);
}

class ConfiguracaoOnibusRow extends SupabaseDataRow {
  ConfiguracaoOnibusRow(Map<String, dynamic> data) : super(data);

  @override
  SupabaseTable get table => ConfiguracaoOnibusTable();

  int get id => getField<int>('id')!;
  set id(int value) => setField<int>('id', value);

  int? get capacidadeTotal => getField<int>('capacidade_total');
  set capacidadeTotal(int? value) => setField<int>('capacidade_total', value);

  String? get statusManual => getField<String>('status_manual');
  set statusManual(String? value) => setField<String>('status_manual', value);

  int get diaAbertura => getField<int>('dia_abertura')!;
  set diaAbertura(int value) => setField<int>('dia_abertura', value);

  PostgresTime? get horaAbertura => getField<PostgresTime>('hora_abertura');
  set horaAbertura(PostgresTime? value) =>
      setField<PostgresTime>('hora_abertura', value);

  int get diaFechamento => getField<int>('dia_fechamento')!;
  set diaFechamento(int value) => setField<int>('dia_fechamento', value);

  PostgresTime? get horaFechamento => getField<PostgresTime>('hora_fechamento');
  set horaFechamento(PostgresTime? value) =>
      setField<PostgresTime>('hora_fechamento', value);

  PostgresTime? get horarioPartidaIda =>
      getField<PostgresTime>('horario_partida_ida');
  set horarioPartidaIda(PostgresTime? value) =>
      setField<PostgresTime>('horario_partida_ida', value);

  PostgresTime? get horarioPartidaVolta =>
      getField<PostgresTime>('horario_partida_volta');
  set horarioPartidaVolta(PostgresTime? value) =>
      setField<PostgresTime>('horario_partida_volta', value);
}
