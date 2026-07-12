import '/backend/supabase/supabase.dart';
import '/flutter_flow/flutter_flow_util.dart';
import '/index.dart';
import 'tela_principal_widget.dart' show TelaPrincipalWidget;
import 'package:flutter/material.dart';

class TelaPrincipalModel extends FlutterFlowModel<TelaPrincipalWidget> {
  ///  State fields for stateful widgets in this page.

  Stream<List<InscricoesAtuaisRow>>? telaPrincipalSupabaseStream;
  // Stores action output result for [Backend Call - Query Rows] action in TelaPrincipal widget.
  List<PerfisRow>? dadosAluno;
  // Stores action output result for [Backend Call - Query Rows] action in TelaPrincipal widget.
  List<ConfiguracaoOnibusRow>? dadosJanela;
  Stream<List<ConfiguracaoOnibusRow>>? stackSupabaseStream;
  Stream<List<InscricoesAtuaisRow>>? condicionalCardSupabaseStream;

  @override
  void initState(BuildContext context) {}

  @override
  void dispose() {}
}
