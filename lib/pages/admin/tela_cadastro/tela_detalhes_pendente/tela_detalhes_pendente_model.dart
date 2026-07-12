import '/backend/supabase/supabase.dart';
import '/components/doc_preview/doc_preview_widget.dart';
import '/components/info_row2/info_row2_widget.dart';
import '/flutter_flow/flutter_flow_util.dart';
import '/index.dart';
import 'tela_detalhes_pendente_widget.dart' show TelaDetalhesPendenteWidget;
import 'package:flutter/material.dart';

class TelaDetalhesPendenteModel
    extends FlutterFlowModel<TelaDetalhesPendenteWidget> {
  ///  State fields for stateful widgets in this page.

  // Model for InfoRow.
  late InfoRow2Model infoRowModel1;
  // Model for InfoRow.
  late InfoRow2Model infoRowModel2;
  // Model for InfoRow.
  late InfoRow2Model infoRowModel3;
  // Model for InfoRow.
  late InfoRow2Model infoRowModel4;
  Stream<List<PerfisRow>>? infoRowSupabaseStream;
  // Model for DocPreview.
  late DocPreviewModel docPreviewModel1;
  // Model for DocPreview.
  late DocPreviewModel docPreviewModel2;

  @override
  void initState(BuildContext context) {
    infoRowModel1 = createModel(context, () => InfoRow2Model());
    infoRowModel2 = createModel(context, () => InfoRow2Model());
    infoRowModel3 = createModel(context, () => InfoRow2Model());
    infoRowModel4 = createModel(context, () => InfoRow2Model());
    docPreviewModel1 = createModel(context, () => DocPreviewModel());
    docPreviewModel2 = createModel(context, () => DocPreviewModel());
  }

  @override
  void dispose() {
    infoRowModel1.dispose();
    infoRowModel2.dispose();
    infoRowModel3.dispose();
    infoRowModel4.dispose();
    docPreviewModel1.dispose();
    docPreviewModel2.dispose();
  }
}
