import '../database.dart';

class PerfisTable extends SupabaseTable<PerfisRow> {
  @override
  String get tableName => 'perfis';

  @override
  PerfisRow createRow(Map<String, dynamic> data) => PerfisRow(data);
}

class PerfisRow extends SupabaseDataRow {
  PerfisRow(Map<String, dynamic> data) : super(data);

  @override
  SupabaseTable get table => PerfisTable();

  String get id => getField<String>('id')!;
  set id(String value) => setField<String>('id', value);

  String? get nome => getField<String>('nome');
  set nome(String? value) => setField<String>('nome', value);

  String? get cpf => getField<String>('cpf');
  set cpf(String? value) => setField<String>('cpf', value);

  String? get instituicao => getField<String>('instituicao');
  set instituicao(String? value) => setField<String>('instituicao', value);

  String? get curso => getField<String>('curso');
  set curso(String? value) => setField<String>('curso', value);

  String? get anoIngresso => getField<String>('ano_ingresso');
  set anoIngresso(String? value) => setField<String>('ano_ingresso', value);

  String? get anoFormatura => getField<String>('ano_formatura');
  set anoFormatura(String? value) => setField<String>('ano_formatura', value);

  String? get statusAnalise => getField<String>('status_analise');
  set statusAnalise(String? value) => setField<String>('status_analise', value);

  String? get motivoRejeicao => getField<String>('motivo_rejeicao');
  set motivoRejeicao(String? value) =>
      setField<String>('motivo_rejeicao', value);

  String? get rgUrl => getField<String>('rg_url');
  set rgUrl(String? value) => setField<String>('rg_url', value);

  String? get matriculaUrl => getField<String>('matricula_url');
  set matriculaUrl(String? value) => setField<String>('matricula_url', value);

  DateTime? get createdAt => getField<DateTime>('created_at');
  set createdAt(DateTime? value) => setField<DateTime>('created_at', value);

  String get email => getField<String>('email')!;
  set email(String value) => setField<String>('email', value);

  String? get role => getField<String>('role');
  set role(String? value) => setField<String>('role', value);
}
