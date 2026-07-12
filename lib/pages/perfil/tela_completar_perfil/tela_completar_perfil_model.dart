import '/backend/supabase/supabase.dart';
import '/components/tela_perfil/upload_card/upload_card_widget.dart';
import '/flutter_flow/flutter_flow_util.dart';
import '/flutter_flow/form_field_controller.dart';
import '/index.dart';
import 'tela_completar_perfil_widget.dart' show TelaCompletarPerfilWidget;
import 'package:flutter/material.dart';
import 'package:mask_text_input_formatter/mask_text_input_formatter.dart';

class TelaCompletarPerfilModel
    extends FlutterFlowModel<TelaCompletarPerfilWidget> {
  ///  Local state fields for this page.

  bool rgAnexado = false;

  bool matriculaAnexada = false;

  ///  State fields for stateful widgets in this page.

  Stream<List<PerfisRow>>? telaCompletarPerfilSupabaseStream;
  // Stores action output result for [Backend Call - Query Rows] action in TelaCompletarPerfil widget.
  List<PerfisRow>? statusAluno;
  // State field(s) for TextField widget.
  FocusNode? textFieldFocusNode1;
  TextEditingController? textController1;
  String? Function(BuildContext, String?)? textController1Validator;
  // State field(s) for TextField widget.
  FocusNode? textFieldFocusNode2;
  TextEditingController? textController2;
  late MaskTextInputFormatter textFieldMask2;
  String? Function(BuildContext, String?)? textController2Validator;
  // State field(s) for DropDown widget.
  String? dropDownValue1;
  FormFieldController<String>? dropDownValueController1;
  // State field(s) for DropDown widget.
  String? dropDownValue2;
  FormFieldController<String>? dropDownValueController2;
  // State field(s) for TextField widget.
  FocusNode? textFieldFocusNode3;
  TextEditingController? textController3;
  late MaskTextInputFormatter textFieldMask3;
  String? Function(BuildContext, String?)? textController3Validator;
  // State field(s) for TextField widget.
  FocusNode? textFieldFocusNode4;
  TextEditingController? textController4;
  late MaskTextInputFormatter textFieldMask4;
  String? Function(BuildContext, String?)? textController4Validator;
  // Model for upload_rg.
  late UploadCardModel uploadRgModel;
  bool isDataUploading_uploadRg = false;
  FFUploadedFile uploadedLocalFile_uploadRg =
      FFUploadedFile(bytes: Uint8List.fromList([]), originalFilename: '');
  String uploadedFileUrl_uploadRg = '';

  // Model for upload_matricula.
  late UploadCardModel uploadMatriculaModel;
  bool isDataUploading_uploadComprovante = false;
  FFUploadedFile uploadedLocalFile_uploadComprovante =
      FFUploadedFile(bytes: Uint8List.fromList([]), originalFilename: '');
  String uploadedFileUrl_uploadComprovante = '';

  @override
  void initState(BuildContext context) {
    uploadRgModel = createModel(context, () => UploadCardModel());
    uploadMatriculaModel = createModel(context, () => UploadCardModel());
  }

  @override
  void dispose() {
    textFieldFocusNode1?.dispose();
    textController1?.dispose();

    textFieldFocusNode2?.dispose();
    textController2?.dispose();

    textFieldFocusNode3?.dispose();
    textController3?.dispose();

    textFieldFocusNode4?.dispose();
    textController4?.dispose();

    uploadRgModel.dispose();
    uploadMatriculaModel.dispose();
  }
}
