import '../database.dart';

class InscricoesAtuaisTable extends SupabaseTable<InscricoesAtuaisRow> {
  @override
  String get tableName => 'inscricoes_atuais';

  @override
  InscricoesAtuaisRow createRow(Map<String, dynamic> data) =>
      InscricoesAtuaisRow(data);
}

class InscricoesAtuaisRow extends SupabaseDataRow {
  InscricoesAtuaisRow(Map<String, dynamic> data) : super(data);

  @override
  SupabaseTable get table => InscricoesAtuaisTable();

  String get perfilId => getField<String>('perfil_id')!;
  set perfilId(String value) => setField<String>('perfil_id', value);

  String? get pontoEmbarqueIda => getField<String>('ponto_embarque_ida');
  set pontoEmbarqueIda(String? value) =>
      setField<String>('ponto_embarque_ida', value);

  String? get pontoEmbarqueVolta => getField<String>('ponto_embarque_volta');
  set pontoEmbarqueVolta(String? value) =>
      setField<String>('ponto_embarque_volta', value);

  DateTime? get ordemChegada => getField<DateTime>('ordem_chegada');
  set ordemChegada(DateTime? value) =>
      setField<DateTime>('ordem_chegada', value);

  String? get statusVagaIda => getField<String>('status_vaga_ida');
  set statusVagaIda(String? value) =>
      setField<String>('status_vaga_ida', value);

  String? get statusVagaVolta => getField<String>('status_vaga_volta');
  set statusVagaVolta(String? value) =>
      setField<String>('status_vaga_volta', value);

  String? get nomePassageiro => getField<String>('nome_passageiro');
  set nomePassageiro(String? value) =>
      setField<String>('nome_passageiro', value);
}
