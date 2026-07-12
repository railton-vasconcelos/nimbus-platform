import '/flutter_flow/flutter_flow_util.dart';
import '/flutter_flow/form_field_controller.dart';
import 'popup_reprovado_widget.dart' show PopupReprovadoWidget;
import 'package:flutter/material.dart';

class PopupReprovadoModel extends FlutterFlowModel<PopupReprovadoWidget> {
  ///  State fields for stateful widgets in this component.

  // State field(s) for ChoiceChips widget.
  FormFieldController<List<String>>? choiceChipsValueController;
  String? get choiceChipsValue =>
      choiceChipsValueController?.value?.firstOrNull;
  set choiceChipsValue(String? val) =>
      choiceChipsValueController?.value = val != null ? [val] : [];
  // State field(s) for InserirMotivoReprovacao widget.
  FocusNode? inserirMotivoReprovacaoFocusNode;
  TextEditingController? inserirMotivoReprovacaoTextController;
  String? Function(BuildContext, String?)?
      inserirMotivoReprovacaoTextControllerValidator;

  @override
  void initState(BuildContext context) {}

  @override
  void dispose() {
    inserirMotivoReprovacaoFocusNode?.dispose();
    inserirMotivoReprovacaoTextController?.dispose();
  }
}
