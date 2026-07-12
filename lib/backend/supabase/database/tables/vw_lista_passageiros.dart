import '../database.dart';

class VwListaPassageirosTable extends SupabaseTable<VwListaPassageirosRow> {
  @override
  String get tableName => 'vw_lista_passageiros';

  @override
  VwListaPassageirosRow createRow(Map<String, dynamic> data) =>
      VwListaPassageirosRow(data);
}

class VwListaPassageirosRow extends SupabaseDataRow {
  VwListaPassageirosRow(Map<String, dynamic> data) : super(data);

  @override
  SupabaseTable get table => VwListaPassageirosTable();

  String? get perfilId => getField<String>('perfil_id');
  set perfilId(String? value) => setField<String>('perfil_id', value);

  String? get passageiroNome => getField<String>('passageiro_nome');
  set passageiroNome(String? value) =>
      setField<String>('passageiro_nome', value);

  String? get pontoEmbarqueIda => getField<String>('ponto_embarque_ida');
  set pontoEmbarqueIda(String? value) =>
      setField<String>('ponto_embarque_ida', value);

  String? get pontoEmbarqueVolta => getField<String>('ponto_embarque_volta');
  set pontoEmbarqueVolta(String? value) =>
      setField<String>('ponto_embarque_volta', value);

  String? get statusVagaIda => getField<String>('status_vaga_ida');
  set statusVagaIda(String? value) =>
      setField<String>('status_vaga_ida', value);

  String? get statusVagaVolta => getField<String>('status_vaga_volta');
  set statusVagaVolta(String? value) =>
      setField<String>('status_vaga_volta', value);

  DateTime? get ordemChegada => getField<DateTime>('ordem_chegada');
  set ordemChegada(DateTime? value) =>
      setField<DateTime>('ordem_chegada', value);
}
