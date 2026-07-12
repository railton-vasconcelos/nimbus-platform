import '../database.dart';

class EstudantesTable extends SupabaseTable<EstudantesRow> {
  @override
  String get tableName => 'estudantes';

  @override
  EstudantesRow createRow(Map<String, dynamic> data) => EstudantesRow(data);
}

class EstudantesRow extends SupabaseDataRow {
  EstudantesRow(Map<String, dynamic> data) : super(data);

  @override
  SupabaseTable get table => EstudantesTable();

  String? get id => getField<String>('id');
  set id(String? value) => setField<String>('id', value);

  String get nome => getField<String>('nome')!;
  set nome(String value) => setField<String>('nome', value);

  String get email => getField<String>('email')!;
  set email(String value) => setField<String>('email', value);

  String get codigoPessoal => getField<String>('codigo_pessoal')!;
  set codigoPessoal(String value) => setField<String>('codigo_pessoal', value);

  String? get instituicao => getField<String>('instituicao');
  set instituicao(String? value) => setField<String>('instituicao', value);

  String? get curso => getField<String>('curso');
  set curso(String? value) => setField<String>('curso', value);

  String? get statusCadastro => getField<String>('status_cadastro');
  set statusCadastro(String? value) =>
      setField<String>('status_cadastro', value);
}
