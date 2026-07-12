import '../database.dart';

class InstituicoesTable extends SupabaseTable<InstituicoesRow> {
  @override
  String get tableName => 'instituicoes';

  @override
  InstituicoesRow createRow(Map<String, dynamic> data) => InstituicoesRow(data);
}

class InstituicoesRow extends SupabaseDataRow {
  InstituicoesRow(Map<String, dynamic> data) : super(data);

  @override
  SupabaseTable get table => InstituicoesTable();

  String? get id => getField<String>('id');
  set id(String? value) => setField<String>('id', value);

  String get nome => getField<String>('nome')!;
  set nome(String value) => setField<String>('nome', value);

  DateTime? get createdAt => getField<DateTime>('created_at');
  set createdAt(DateTime? value) => setField<DateTime>('created_at', value);
}
