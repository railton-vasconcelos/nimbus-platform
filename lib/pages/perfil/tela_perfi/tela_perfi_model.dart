import '/components/tela_perfil/inicial/document_row/document_row_widget.dart';
import '/components/tela_perfil/inicial/info_row/info_row_widget.dart';
import '/flutter_flow/flutter_flow_util.dart';
import '/index.dart';
import 'tela_perfi_widget.dart' show TelaPerfiWidget;
import 'package:flutter/material.dart';

class TelaPerfiModel extends FlutterFlowModel<TelaPerfiWidget> {
  ///  State fields for stateful widgets in this page.

  // Model for InfoRow.
  late InfoRowModel infoRowModel1;
  // Model for InfoRow.
  late InfoRowModel infoRowModel2;
  // Model for DocumentRow.
  late DocumentRowModel documentRowModel1;
  // Model for DocumentRow.
  late DocumentRowModel documentRowModel2;

  @override
  void initState(BuildContext context) {
    infoRowModel1 = createModel(context, () => InfoRowModel());
    infoRowModel2 = createModel(context, () => InfoRowModel());
    documentRowModel1 = createModel(context, () => DocumentRowModel());
    documentRowModel2 = createModel(context, () => DocumentRowModel());
  }

  @override
  void dispose() {
    infoRowModel1.dispose();
    infoRowModel2.dispose();
    documentRowModel1.dispose();
    documentRowModel2.dispose();
  }
}
