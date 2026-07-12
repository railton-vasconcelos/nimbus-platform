import '/flutter_flow/flutter_flow_util.dart';
import 'package:flutter/material.dart';
import 'document_row_child2_model.dart';
export 'document_row_child2_model.dart';

class DocumentRowChild2Widget extends StatefulWidget {
  const DocumentRowChild2Widget({super.key});

  @override
  State<DocumentRowChild2Widget> createState() =>
      _DocumentRowChild2WidgetState();
}

class _DocumentRowChild2WidgetState extends State<DocumentRowChild2Widget> {
  late DocumentRowChild2Model _model;

  @override
  void setState(VoidCallback callback) {
    super.setState(callback);
    _model.onUpdate();
  }

  @override
  void initState() {
    super.initState();
    _model = createModel(context, () => DocumentRowChild2Model());
  }

  @override
  void dispose() {
    _model.maybeDispose();

    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Icon(
      Icons.chevron_right_rounded,
      color: Color(0xFFA1A1AA),
      size: 24.0,
    );
  }
}
