import '/flutter_flow/flutter_flow_util.dart';
import '/flutter_flow/form_field_controller.dart';
import '/index.dart';
import 'editar_inst_cur_widget.dart' show EditarInstCurWidget;
import 'package:flutter/material.dart';

class EditarInstCurModel extends FlutterFlowModel<EditarInstCurWidget> {
  ///  Local state fields for this page.

  bool teveAlteracao = false;

  ///  State fields for stateful widgets in this page.

  // State field(s) for dropdowninstituicao widget.
  String? dropdowninstituicaoValue;
  FormFieldController<String>? dropdowninstituicaoValueController;
  // State field(s) for dropdowncurso widget.
  String? dropdowncursoValue;
  FormFieldController<String>? dropdowncursoValueController;

  @override
  void initState(BuildContext context) {}

  @override
  void dispose() {}
}
