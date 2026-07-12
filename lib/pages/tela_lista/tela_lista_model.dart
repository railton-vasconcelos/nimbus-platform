import '/backend/supabase/supabase.dart';
import '/flutter_flow/flutter_flow_util.dart';
import '/flutter_flow/form_field_controller.dart';
import 'tela_lista_widget.dart' show TelaListaWidget;
import 'package:flutter/material.dart';

class TelaListaModel extends FlutterFlowModel<TelaListaWidget> {
  ///  Local state fields for this page.

  String abaSelecionada = 'ida';

  bool carregandoLista = false;

  ///  State fields for stateful widgets in this page.

  Stream<List<InscricoesAtuaisRow>>? containerSupabaseStream1;
  // State field(s) for ChoiceChips widget.
  FormFieldController<List<String>>? choiceChipsValueController;
  List<String>? get choiceChipsValues => choiceChipsValueController?.value;
  set choiceChipsValues(List<String>? val) =>
      choiceChipsValueController?.value = val;
  Stream<List<InscricoesAtuaisRow>>? lvListaPassageirosSupabaseStream1;
  Stream<List<InscricoesAtuaisRow>>? containerSupabaseStream2;
  Stream<List<InscricoesAtuaisRow>>? lvListaPassageirosSupabaseStream2;

  @override
  void initState(BuildContext context) {}

  @override
  void dispose() {}
}
