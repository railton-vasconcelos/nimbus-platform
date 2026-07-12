import '/backend/supabase/supabase.dart';
import '/components/componente_documento/componente_documento_widget.dart';
import '/components/doc_preview/doc_preview_widget.dart';
import '/components/info_row2/info_row2_widget.dart';
import '/components/popup_reprovado_widget.dart';
import '/flutter_flow/flutter_flow_icon_button.dart';
import '/flutter_flow/flutter_flow_theme.dart';
import '/flutter_flow/flutter_flow_util.dart';
import '/index.dart';
import 'package:flutter/material.dart';
import 'package:flutter/scheduler.dart';
import 'package:google_fonts/google_fonts.dart';
import 'tela_detalhes_pendente_model.dart';
export 'tela_detalhes_pendente_model.dart';

class TelaDetalhesPendenteWidget extends StatefulWidget {
  const TelaDetalhesPendenteWidget({
    super.key,
    required this.perfilSelecionado,
  });

  final PerfisRow? perfilSelecionado;

  static String routeName = 'TelaDetalhesPendente';
  static String routePath = '/telaDetalhesPendente';

  @override
  State<TelaDetalhesPendenteWidget> createState() =>
      _TelaDetalhesPendenteWidgetState();
}

class _TelaDetalhesPendenteWidgetState
    extends State<TelaDetalhesPendenteWidget> {
  late TelaDetalhesPendenteModel _model;

  final scaffoldKey = GlobalKey<ScaffoldState>();

  @override
  void initState() {
    super.initState();
    _model = createModel(context, () => TelaDetalhesPendenteModel());

    // On page load action.
    SchedulerBinding.instance.addPostFrameCallback((_) async {
      safeSetState(() {});
    });
  }

  @override
  void dispose() {
    _model.dispose();

    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: () {
        FocusScope.of(context).unfocus();
        FocusManager.instance.primaryFocus?.unfocus();
      },
      child: Scaffold(
        key: scaffoldKey,
        backgroundColor: Color(0xFF09090B),
        body: SingleChildScrollView(
          primary: false,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            mainAxisAlignment: MainAxisAlignment.start,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Padding(
                padding: EdgeInsets.all(24.0),
                child: Container(
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    mainAxisAlignment: MainAxisAlignment.start,
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      Row(
                        mainAxisSize: MainAxisSize.max,
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        crossAxisAlignment: CrossAxisAlignment.center,
                        children: [
                          FlutterFlowIconButton(
                            borderRadius: 8.0,
                            buttonSize: 40.0,
                            fillColor: Colors.transparent,
                            icon: Icon(
                              Icons.arrow_back_rounded,
                              color: Colors.white,
                              size: 24.0,
                            ),
                            onPressed: () async {
                              context
                                  .pushNamed(TelaListaCadastroWidget.routeName);
                            },
                          ),
                          Container(
                            decoration: BoxDecoration(
                              color: Color(0xFF451A03),
                              borderRadius: BorderRadius.circular(20.0),
                              shape: BoxShape.rectangle,
                              border: Border.all(
                                color: Color(0xFFF59E0B),
                                width: 1.0,
                              ),
                            ),
                            child: Padding(
                              padding: EdgeInsetsDirectional.fromSTEB(
                                  12.0, 6.0, 12.0, 6.0),
                              child: Container(
                                child: Text(
                                  () {
                                    if (widget
                                            .perfilSelecionado?.statusAnalise ==
                                        'pendente') {
                                      return 'PENDENTE';
                                    } else if (widget
                                            .perfilSelecionado?.statusAnalise ==
                                        'APROVADO') {
                                      return 'APROVADO';
                                    } else {
                                      return 'REPROVADO';
                                    }
                                  }(),
                                  style: FlutterFlowTheme.of(context)
                                      .bodyMedium
                                      .override(
                                        font: GoogleFonts.inter(
                                          fontWeight: FontWeight.bold,
                                          fontStyle:
                                              FlutterFlowTheme.of(context)
                                                  .bodyMedium
                                                  .fontStyle,
                                        ),
                                        color: Color(0xFFF59E0B),
                                        fontSize: 10.0,
                                        letterSpacing: 0.0,
                                        fontWeight: FontWeight.bold,
                                        fontStyle: FlutterFlowTheme.of(context)
                                            .bodyMedium
                                            .fontStyle,
                                        lineHeight: 1.4,
                                      ),
                                ),
                              ),
                            ),
                          ),
                        ],
                      ),
                      Padding(
                        padding:
                            EdgeInsetsDirectional.fromSTEB(0.0, 16.0, 0.0, 0.0),
                        child: Container(
                          child: Column(
                            mainAxisSize: MainAxisSize.min,
                            mainAxisAlignment: MainAxisAlignment.start,
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                valueOrDefault<String>(
                                  widget.perfilSelecionado?.nome,
                                  'nome',
                                ),
                                style: FlutterFlowTheme.of(context)
                                    .bodyMedium
                                    .override(
                                      font: GoogleFonts.inter(
                                        fontWeight: FontWeight.bold,
                                        fontStyle: FlutterFlowTheme.of(context)
                                            .bodyMedium
                                            .fontStyle,
                                      ),
                                      color: Colors.white,
                                      fontSize: 26.0,
                                      letterSpacing: 0.0,
                                      fontWeight: FontWeight.bold,
                                      fontStyle: FlutterFlowTheme.of(context)
                                          .bodyMedium
                                          .fontStyle,
                                      lineHeight: 1.4,
                                    ),
                              ),
                              Padding(
                                padding: EdgeInsetsDirectional.fromSTEB(
                                    0.0, 4.0, 0.0, 0.0),
                                child: Container(
                                  child: Text(
                                    dateTimeFormat("d/M H:mm",
                                        widget.perfilSelecionado!.createdAt!),
                                    style: FlutterFlowTheme.of(context)
                                        .bodyMedium
                                        .override(
                                          font: GoogleFonts.inter(
                                            fontWeight:
                                                FlutterFlowTheme.of(context)
                                                    .bodyMedium
                                                    .fontWeight,
                                            fontStyle:
                                                FlutterFlowTheme.of(context)
                                                    .bodyMedium
                                                    .fontStyle,
                                          ),
                                          color: Color(0xFF71717A),
                                          fontSize: 13.0,
                                          letterSpacing: 0.0,
                                          fontWeight:
                                              FlutterFlowTheme.of(context)
                                                  .bodyMedium
                                                  .fontWeight,
                                          fontStyle:
                                              FlutterFlowTheme.of(context)
                                                  .bodyMedium
                                                  .fontStyle,
                                          lineHeight: 1.4,
                                        ),
                                  ),
                                ),
                              ),
                            ],
                          ),
                        ),
                      ),
                      Padding(
                        padding:
                            EdgeInsetsDirectional.fromSTEB(0.0, 24.0, 0.0, 0.0),
                        child: Container(
                          child: Container(
                            decoration: BoxDecoration(
                              color: Color(0xFF18181B),
                              borderRadius: BorderRadius.circular(20.0),
                              shape: BoxShape.rectangle,
                              border: Border.all(
                                color: Color(0xFF27272A),
                                width: 1.0,
                              ),
                            ),
                            child: Padding(
                              padding: EdgeInsets.all(16.0),
                              child: Container(
                                child: Column(
                                  mainAxisSize: MainAxisSize.min,
                                  mainAxisAlignment: MainAxisAlignment.start,
                                  crossAxisAlignment: CrossAxisAlignment.center,
                                  children: [
                                    wrapWithModel(
                                      model: _model.infoRowModel1,
                                      updateCallback: () => safeSetState(() {}),
                                      child: InfoRow2Widget(
                                        icon: Icon(
                                          Icons.apartment_rounded,
                                          color: Color(0xFF10B981),
                                          size: 18.0,
                                        ),
                                        iconColor: Color(0xFF10B981),
                                        label: 'INSTITUIÇÃO',
                                        value: valueOrDefault<String>(
                                          widget
                                              .perfilSelecionado?.instituicao,
                                          '[instituição]',
                                        ),
                                      ),
                                    ),
                                    wrapWithModel(
                                      model: _model.infoRowModel2,
                                      updateCallback: () => safeSetState(() {}),
                                      child: InfoRow2Widget(
                                        icon: Icon(
                                          Icons.school_rounded,
                                          color: Color(0xFF10B981),
                                          size: 18.0,
                                        ),
                                        iconColor: Color(0xFF10B981),
                                        label: 'CURSO',
                                        value: valueOrDefault<String>(
                                          widget.perfilSelecionado?.curso,
                                          '[curso]',
                                        ),
                                      ),
                                    ),
                                    wrapWithModel(
                                      model: _model.infoRowModel3,
                                      updateCallback: () => safeSetState(() {}),
                                      child: InfoRow2Widget(
                                        icon: Icon(
                                          Icons.mail_rounded,
                                          color: Color(0xFFA1A1AA),
                                          size: 18.0,
                                        ),
                                        iconColor: Color(0xFFA1A1AA),
                                        label: 'E-MAIL',
                                        value: valueOrDefault<String>(
                                          widget.perfilSelecionado?.email,
                                          '[emai]',
                                        ),
                                      ),
                                    ),
                                    if (widget.perfilSelecionado
                                                ?.motivoRejeicao !=
                                            null &&
                                        widget.perfilSelecionado
                                                ?.motivoRejeicao !=
                                            '')
                                      StreamBuilder<List<PerfisRow>>(
                                        stream: _model.infoRowSupabaseStream ??=
                                            SupaFlow.client
                                                .from("perfis")
                                                .stream(primaryKey: ['id'])
                                                .eqOrNull(
                                                  'id',
                                                  widget.perfilSelecionado?.id,
                                                )
                                                .map((list) => list
                                                    .map((item) =>
                                                        PerfisRow(item))
                                                    .toList()),
                                        builder: (context, snapshot) {
                                          // Customize what your widget looks like when it's loading.
                                          if (!snapshot.hasData) {
                                            return Center(
                                              child: SizedBox(
                                                width: 50.0,
                                                height: 50.0,
                                                child:
                                                    CircularProgressIndicator(
                                                  valueColor:
                                                      AlwaysStoppedAnimation<
                                                          Color>(
                                                    FlutterFlowTheme.of(context)
                                                        .primary,
                                                  ),
                                                ),
                                              ),
                                            );
                                          }
                                          List<PerfisRow> infoRowPerfisRowList =
                                              snapshot.data!;

                                          final infoRowPerfisRow =
                                              infoRowPerfisRowList.isNotEmpty
                                                  ? infoRowPerfisRowList.first
                                                  : null;

                                          return wrapWithModel(
                                            model: _model.infoRowModel4,
                                            updateCallback: () =>
                                                safeSetState(() {}),
                                            child: InfoRow2Widget(
                                              icon: Icon(
                                                Icons.remove_circle,
                                                color: Color(0xFFA1A1AA),
                                                size: 18.0,
                                              ),
                                              iconColor: Color(0xFFA1A1AA),
                                              label: 'MOTIVO REPROVAÇÃO',
                                              value: infoRowPerfisRow
                                                  ?.motivoRejeicao,
                                            ),
                                          );
                                        },
                                      ),
                                  ].divide(SizedBox(height: 16.0)),
                                ),
                              ),
                            ),
                          ),
                        ),
                      ),
                      Padding(
                        padding: EdgeInsetsDirectional.fromSTEB(
                            0.0, 32.0, 0.0, 12.0),
                        child: Container(
                          child: Text(
                            'DOCUMENTAÇÃO PARA ANÁLISE',
                            style: FlutterFlowTheme.of(context)
                                .bodyMedium
                                .override(
                                  font: GoogleFonts.inter(
                                    fontWeight: FontWeight.bold,
                                    fontStyle: FlutterFlowTheme.of(context)
                                        .bodyMedium
                                        .fontStyle,
                                  ),
                                  color: Color(0xFFA1A1AA),
                                  fontSize: 11.0,
                                  letterSpacing: 0.0,
                                  fontWeight: FontWeight.bold,
                                  fontStyle: FlutterFlowTheme.of(context)
                                      .bodyMedium
                                      .fontStyle,
                                  lineHeight: 1.4,
                                ),
                          ),
                        ),
                      ),
                      Row(
                        mainAxisSize: MainAxisSize.max,
                        mainAxisAlignment: MainAxisAlignment.start,
                        crossAxisAlignment: CrossAxisAlignment.center,
                        children: [
                          Expanded(
                            flex: 1,
                            child: InkWell(
                              splashColor: Colors.transparent,
                              focusColor: Colors.transparent,
                              hoverColor: Colors.transparent,
                              highlightColor: Colors.transparent,
                              onTap: () async {
                                await showModalBottomSheet(
                                  isScrollControlled: true,
                                  backgroundColor: Colors.transparent,
                                  barrierColor: Colors.black,
                                  context: context,
                                  builder: (context) {
                                    return GestureDetector(
                                      onTap: () {
                                        FocusScope.of(context).unfocus();
                                        FocusManager.instance.primaryFocus
                                            ?.unfocus();
                                      },
                                      child: Padding(
                                        padding:
                                            MediaQuery.viewInsetsOf(context),
                                        child: ComponenteDocumentoWidget(
                                          isPdf: false,
                                          urlImagem:
                                              widget.perfilSelecionado!.rgUrl!,
                                          urlPdf: '',
                                        ),
                                      ),
                                    );
                                  },
                                ).then((value) => safeSetState(() {}));
                              },
                              child: wrapWithModel(
                                model: _model.docPreviewModel1,
                                updateCallback: () => safeSetState(() {}),
                                child: DocPreviewWidget(
                                  color: Color(0xFF10B981),
                                  icon: Icon(
                                    Icons.badge_rounded,
                                    size: 28.0,
                                  ),
                                  doc: 'RG',
                                ),
                              ),
                            ),
                          ),
                          Expanded(
                            flex: 1,
                            child: InkWell(
                              splashColor: Colors.transparent,
                              focusColor: Colors.transparent,
                              hoverColor: Colors.transparent,
                              highlightColor: Colors.transparent,
                              onTap: () async {
                                await showModalBottomSheet(
                                  isScrollControlled: true,
                                  backgroundColor: Colors.transparent,
                                  barrierColor: Colors.black,
                                  context: context,
                                  builder: (context) {
                                    return GestureDetector(
                                      onTap: () {
                                        FocusScope.of(context).unfocus();
                                        FocusManager.instance.primaryFocus
                                            ?.unfocus();
                                      },
                                      child: Padding(
                                        padding:
                                            MediaQuery.viewInsetsOf(context),
                                        child: ComponenteDocumentoWidget(
                                          isPdf: true,
                                          urlImagem: '',
                                          urlPdf: widget
                                              .perfilSelecionado!.matriculaUrl!,
                                        ),
                                      ),
                                    );
                                  },
                                ).then((value) => safeSetState(() {}));
                              },
                              child: wrapWithModel(
                                model: _model.docPreviewModel2,
                                updateCallback: () => safeSetState(() {}),
                                child: DocPreviewWidget(
                                  color: Color(0xFF10B981),
                                  icon: Icon(
                                    Icons.badge_rounded,
                                    size: 28.0,
                                  ),
                                  doc: 'Matrícula',
                                ),
                              ),
                            ),
                          ),
                        ].divide(SizedBox(width: 16.0)),
                      ),
                      Container(
                        height: 40.0,
                      ),
                      Column(
                        mainAxisSize: MainAxisSize.min,
                        mainAxisAlignment: MainAxisAlignment.start,
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          Row(
                            mainAxisSize: MainAxisSize.max,
                            mainAxisAlignment: MainAxisAlignment.start,
                            crossAxisAlignment: CrossAxisAlignment.center,
                            children: [
                              Expanded(
                                flex: 40,
                                child: InkWell(
                                  splashColor: Colors.transparent,
                                  focusColor: Colors.transparent,
                                  hoverColor: Colors.transparent,
                                  highlightColor: Colors.transparent,
                                  onTap: () async {
                                    await showModalBottomSheet(
                                      isScrollControlled: true,
                                      backgroundColor: Colors.transparent,
                                      enableDrag: false,
                                      context: context,
                                      builder: (context) {
                                        return GestureDetector(
                                          onTap: () {
                                            FocusScope.of(context).unfocus();
                                            FocusManager.instance.primaryFocus
                                                ?.unfocus();
                                          },
                                          child: Padding(
                                            padding: MediaQuery.viewInsetsOf(
                                                context),
                                            child: PopupReprovadoWidget(
                                              perfilSelecionado:
                                                  widget.perfilSelecionado!,
                                            ),
                                          ),
                                        );
                                      },
                                    ).then((value) => safeSetState(() {}));
                                  },
                                  child: Container(
                                    height: 56.0,
                                    decoration: BoxDecoration(
                                      borderRadius: BorderRadius.circular(18.0),
                                      shape: BoxShape.rectangle,
                                      border: Border.all(
                                        color: Color(0xFFEF4444),
                                        width: 1.5,
                                      ),
                                    ),
                                    alignment: AlignmentDirectional(0.0, 0.0),
                                    child: Text(
                                      'REJEITAR',
                                      style: FlutterFlowTheme.of(context)
                                          .bodyMedium
                                          .override(
                                            font: GoogleFonts.inter(
                                              fontWeight: FontWeight.bold,
                                              fontStyle:
                                                  FlutterFlowTheme.of(context)
                                                      .bodyMedium
                                                      .fontStyle,
                                            ),
                                            color: Color(0xFFEF4444),
                                            fontSize: 14.0,
                                            letterSpacing: 0.0,
                                            fontWeight: FontWeight.bold,
                                            fontStyle:
                                                FlutterFlowTheme.of(context)
                                                    .bodyMedium
                                                    .fontStyle,
                                            lineHeight: 1.4,
                                          ),
                                    ),
                                  ),
                                ),
                              ),
                              Expanded(
                                flex: 60,
                                child: InkWell(
                                  splashColor: Colors.transparent,
                                  focusColor: Colors.transparent,
                                  hoverColor: Colors.transparent,
                                  highlightColor: Colors.transparent,
                                  onTap: () async {
                                    await PerfisTable().update(
                                      data: {
                                        'status_analise': 'aprovado',
                                      },
                                      matchingRows: (rows) => rows.eqOrNull(
                                        'id',
                                        widget.perfilSelecionado?.id,
                                      ),
                                    );
                                    ScaffoldMessenger.of(context).showSnackBar(
                                      SnackBar(
                                        content: Text(
                                          'Aprovado.',
                                          style: TextStyle(
                                            color: FlutterFlowTheme.of(context)
                                                .primaryText,
                                          ),
                                        ),
                                        duration: Duration(milliseconds: 2000),
                                        backgroundColor:
                                            FlutterFlowTheme.of(context)
                                                .secondary,
                                      ),
                                    );

                                    context.pushNamed(
                                        TelaListaCadastroWidget.routeName);
                                  },
                                  child: Container(
                                    height: 56.0,
                                    decoration: BoxDecoration(
                                      color: Color(0xFF10B981),
                                      borderRadius: BorderRadius.circular(18.0),
                                      shape: BoxShape.rectangle,
                                    ),
                                    alignment: AlignmentDirectional(0.0, 0.0),
                                    child: Text(
                                      'APROVAR',
                                      style: FlutterFlowTheme.of(context)
                                          .bodyMedium
                                          .override(
                                            font: GoogleFonts.inter(
                                              fontWeight: FontWeight.bold,
                                              fontStyle:
                                                  FlutterFlowTheme.of(context)
                                                      .bodyMedium
                                                      .fontStyle,
                                            ),
                                            color: Colors.black,
                                            fontSize: 14.0,
                                            letterSpacing: 0.0,
                                            fontWeight: FontWeight.bold,
                                            fontStyle:
                                                FlutterFlowTheme.of(context)
                                                    .bodyMedium
                                                    .fontStyle,
                                            lineHeight: 1.4,
                                          ),
                                    ),
                                  ),
                                ),
                              ),
                            ].divide(SizedBox(width: 12.0)),
                          ),
                          Container(
                            alignment: AlignmentDirectional(0.0, 0.0),
                            child: Text(
                              'Aprovar com Pendência Documental',
                              style: FlutterFlowTheme.of(context)
                                  .bodyMedium
                                  .override(
                                    font: GoogleFonts.inter(
                                      fontWeight: FlutterFlowTheme.of(context)
                                          .bodyMedium
                                          .fontWeight,
                                      fontStyle: FlutterFlowTheme.of(context)
                                          .bodyMedium
                                          .fontStyle,
                                    ),
                                    color: Color(0xFFF59E0B),
                                    fontSize: 13.0,
                                    letterSpacing: 0.0,
                                    fontWeight: FlutterFlowTheme.of(context)
                                        .bodyMedium
                                        .fontWeight,
                                    fontStyle: FlutterFlowTheme.of(context)
                                        .bodyMedium
                                        .fontStyle,
                                    decoration: TextDecoration.underline,
                                    lineHeight: 1.4,
                                  ),
                            ),
                          ),
                        ].divide(SizedBox(height: 16.0)),
                      ),
                    ],
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
