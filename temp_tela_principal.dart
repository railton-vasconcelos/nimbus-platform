import '/auth/supabase_auth/auth_util.dart';
import '/backend/supabase/supabase.dart';
import '/components/forms/formulario_gerenciar/formulario_gerenciar_widget.dart';
import '/components/forms/formulario_interesse/formulario_interesse_widget.dart';
import '/flutter_flow/flutter_flow_theme.dart';
import '/flutter_flow/flutter_flow_util.dart';
import '/custom_code/actions/index.dart' as actions;
import '/flutter_flow/custom_functions.dart' as functions;
import '/index.dart';
import 'package:styled_divider/styled_divider.dart';
import 'package:flutter/material.dart';
import 'package:flutter/scheduler.dart';
import 'package:font_awesome_flutter/font_awesome_flutter.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:percent_indicator/percent_indicator.dart';
import 'package:provider/provider.dart';
import 'tela_principal_model.dart';
export 'tela_principal_model.dart';

class TelaPrincipalWidget extends StatefulWidget {
  const TelaPrincipalWidget({super.key});

  static String routeName = 'TelaPrincipal';
  static String routePath = '/telaPrincipal';

  @override
  State<TelaPrincipalWidget> createState() => _TelaPrincipalWidgetState();
}

class _TelaPrincipalWidgetState extends State<TelaPrincipalWidget> {
  late TelaPrincipalModel _model;

  final scaffoldKey = GlobalKey<ScaffoldState>();

  @override
  void initState() {
    super.initState();
    _model = createModel(context, () => TelaPrincipalModel());

    // On page load action.
    SchedulerBinding.instance.addPostFrameCallback((_) async {
      _model.dadosAluno = await PerfisTable().queryRows(
        queryFn: (q) => q.eqOrNull(
          'id',
          currentUserUid,
        ),
      );
      if ((_model.dadosAluno?.firstOrNull?.statusAnalise == 'pendente') ||
          (_model.dadosAluno?.firstOrNull?.statusAnalise == 'incompleto')) {
        // caso_pendente

        context.goNamed(
          TelaCompletarPerfilWidget.routeName,
          extra: <String, dynamic>{
            '__transition_info__': TransitionInfo(
              hasTransition: true,
              transitionType: PageTransitionType.fade,
              duration: Duration(milliseconds: 0),
            ),
          },
        );
      } else {
        if (_model.dadosAluno?.firstOrNull?.statusAnalise == 'reprovado') {
          context.goNamed(
            TelaReprovadoWidget.routeName,
            extra: <String, dynamic>{
              '__transition_info__': TransitionInfo(
                hasTransition: true,
                transitionType: PageTransitionType.fade,
                duration: Duration(milliseconds: 0),
              ),
            },
          );
        } else {
          _model.dadosJanela = await ConfiguracaoOnibusTable().queryRows(
            queryFn: (q) => q.eqOrNull(
              'id',
              1,
            ),
          );
          FFAppState().horaAbertura =
              _model.dadosJanela!.firstOrNull!.horaAbertura!.time.toString();
          FFAppState().horaFechamento =
              _model.dadosJanela!.firstOrNull!.horaFechamento!.time.toString();
          FFAppState().diaAbertura =
              _model.dadosJanela!.firstOrNull!.diaAbertura;
          FFAppState().diaFechamento =
              _model.dadosJanela!.firstOrNull!.diaFechamento;
          safeSetState(() {});
          await actions.agendarVerificacaoJanela();
        }
      }
    });
  }

  @override
  void dispose() {
    _model.dispose();

    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    context.watch<FFAppState>();

    return StreamBuilder<List<InscricoesAtuaisRow>>(
      stream: _model.telaPrincipalSupabaseStream ??= SupaFlow.client
          .from("inscricoes_atuais")
          .stream(primaryKey: ['perfil_id']).map(
              (list) => list.map((item) => InscricoesAtuaisRow(item)).toList()),
      builder: (context, snapshot) {
        // Customize what your widget looks like when it's loading.
        if (!snapshot.hasData) {
          return Scaffold(
            backgroundColor: Color(0xFF09090B),
            body: Center(
              child: SizedBox(
                width: 50.0,
                height: 50.0,
                child: CircularProgressIndicator(
                  valueColor: AlwaysStoppedAnimation<Color>(
                    FlutterFlowTheme.of(context).primary,
                  ),
                ),
              ),
            ),
          );
        }
        List<InscricoesAtuaisRow> telaPrincipalInscricoesAtuaisRowList =
            snapshot.data!;

        return GestureDetector(
          onTap: () {
            FocusScope.of(context).unfocus();
            FocusManager.instance.primaryFocus?.unfocus();
          },
          child: Scaffold(
            key: scaffoldKey,
            backgroundColor: Color(0xFF09090B),
            body: SafeArea(
              top: true,
              child: Padding(
                padding: EdgeInsetsDirectional.fromSTEB(0.0, 46.0, 0.0, 0.0),
                child: Column(
                  mainAxisSize: MainAxisSize.max,
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    FutureBuilder<List<PerfisRow>>(
                      future: PerfisTable().querySingleRow(
                        queryFn: (q) => q.eqOrNull(
                          'id',
                          currentUserUid,
                        ),
                      ),
                      builder: (context, snapshot) {
                        // Customize what your widget looks like when it's loading.
                        if (!snapshot.hasData) {
                          return Center(
                            child: SizedBox(
                              width: 50.0,
                              height: 50.0,
                              child: CircularProgressIndicator(
                                valueColor: AlwaysStoppedAnimation<Color>(
                                  FlutterFlowTheme.of(context).primary,
                                ),
                              ),
                            ),
                          );
                        }
                        List<PerfisRow> rowPerfisRowList = snapshot.data!;

                        final rowPerfisRow = rowPerfisRowList.isNotEmpty
                            ? rowPerfisRowList.first
                            : null;

                        return Row(
                          mainAxisSize: MainAxisSize.max,
                          mainAxisAlignment: MainAxisAlignment.center,
                          crossAxisAlignment: CrossAxisAlignment.center,
                          children: [
                            Padding(
                              padding: EdgeInsetsDirectional.fromSTEB(
                                  20.0, 0.0, 0.0, 0.0),
                              child: RichText(
                                textScaler: MediaQuery.of(context).textScaler,
                                text: TextSpan(
                                  children: [
                                    TextSpan(
                                      text: 'Bem-vindo, \n',
                                      style: FlutterFlowTheme.of(context)
                                          .bodyMedium
                                          .override(
                                            font: GoogleFonts.inter(
                                              fontWeight: FontWeight.w600,
                                              fontStyle:
                                                  FlutterFlowTheme.of(context)
                                                      .bodyMedium
                                                      .fontStyle,
                                            ),
                                            fontSize: 14.0,
                                            letterSpacing: 0.0,
                                            fontWeight: FontWeight.w600,
                                            fontStyle:
                                                FlutterFlowTheme.of(context)
                                                    .bodyMedium
                                                    .fontStyle,
                                          ),
                                    ),
                                    TextSpan(
                                      text: valueOrDefault<String>(
                                        rowPerfisRow?.nome,
                                        '0',
                                      ),
                                      style: TextStyle(
                                        fontSize: 20.0,
                                      ),
                                    )
                                  ],
                                  style: FlutterFlowTheme.of(context)
                                      .bodyMedium
                                      .override(
                                        font: GoogleFonts.inter(
                                          fontWeight: FontWeight.w600,
                                          fontStyle:
                                              FlutterFlowTheme.of(context)
                                                  .bodyMedium
                                                  .fontStyle,
                                        ),
                                        fontSize: 16.0,
                                        letterSpacing: 0.0,
                                        fontWeight: FontWeight.w600,
                                        fontStyle: FlutterFlowTheme.of(context)
                                            .bodyMedium
                                            .fontStyle,
                                        lineHeight: 1.6,
                                      ),
                                ),
                              ),
                            ),
                            Flexible(
                              child: Align(
                                alignment: AlignmentDirectional(1.0, 0.0),
                                child: Row(
                                  mainAxisSize: MainAxisSize.max,
                                  mainAxisAlignment: MainAxisAlignment.start,
                                  children: [
                                    if (rowPerfisRow?.role == 'admin')
                                      Expanded(
                                        child: Align(
                                          alignment:
                                              AlignmentDirectional(1.0, 0.0),
                                          child: Padding(
                                            padding:
                                                EdgeInsetsDirectional.fromSTEB(
                                                    0.0, 0.0, 30.0, 0.0),
                                            child: InkWell(
                                              splashColor: Colors.transparent,
                                              focusColor: Colors.transparent,
                                              hoverColor: Colors.transparent,
                                              highlightColor:
                                                  Colors.transparent,
                                              onTap: () async {
                                                context.pushNamed(
                                                  TelaAdminWidget.routeName,
                                                  extra: <String, dynamic>{
                                                    '__transition_info__':
                                                        TransitionInfo(
                                                      hasTransition: true,
                                                      transitionType:
                                                          PageTransitionType
                                                              .fade,
                                                    ),
                                                  },
                                                );
                                              },
                                              child: FaIcon(
                                                FontAwesomeIcons.khanda,
                                                color: Color(0xFF10B981),
                                                size: 46.0,
                                              ),
                                            ),
                                          ),
                                        ),
                                      ),
                                    Align(
                                      alignment: AlignmentDirectional(1.0, 0.0),
                                      child: Padding(
                                        padding: EdgeInsetsDirectional.fromSTEB(
                                            0.0, 0.0, 40.0, 0.0),
                                        child: InkWell(
                                          splashColor: Colors.transparent,
                                          focusColor: Colors.transparent,
                                          hoverColor: Colors.transparent,
                                          highlightColor: Colors.transparent,
                                          onTap: () async {
                                            context.pushNamed(
                                              TelaPerfiWidget.routeName,
                                              extra: <String, dynamic>{
                                                '__transition_info__':
                                                    TransitionInfo(
                                                  hasTransition: true,
                                                  transitionType:
                                                      PageTransitionType.fade,
                                                ),
                                              },
                                            );
                                          },
                                          child: Icon(
                                            Icons.person_outline,
                                            color: Color(0xFF10B981),
                                            size: 46.0,
                                          ),
                                        ),
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                            ),
                          ],
                        );
                      },
                    ),
                    Padding(
                      padding:
                          EdgeInsetsDirectional.fromSTEB(12.0, 0.0, 12.0, 0.0),
                      child: StreamBuilder<List<ConfiguracaoOnibusRow>>(
                        stream: _model.stackSupabaseStream ??= SupaFlow.client
                            .from("configuracao_onibus")
                            .stream(primaryKey: ['id']).map((list) => list
                                .map((item) => ConfiguracaoOnibusRow(item))
                                .toList()),
                        builder: (context, snapshot) {
                          // Customize what your widget looks like when it's loading.
                          if (!snapshot.hasData) {
                            return Center(
                              child: SizedBox(
                                width: 50.0,
                                height: 50.0,
                                child: CircularProgressIndicator(
                                  valueColor: AlwaysStoppedAnimation<Color>(
                                    FlutterFlowTheme.of(context).primary,
                                  ),
                                ),
                              ),
                            );
                          }
                          List<ConfiguracaoOnibusRow>
                              stackConfiguracaoOnibusRowList = snapshot.data!;

                          final stackConfiguracaoOnibusRow =
                              stackConfiguracaoOnibusRowList.isNotEmpty
                                  ? stackConfiguracaoOnibusRowList.first
                                  : null;

                          return Stack(
                            children: [
                              Align(
                                alignment: AlignmentDirectional(0.0, 0.0),
                                child: StreamBuilder<List<InscricoesAtuaisRow>>(
                                  stream:
                                      _model.condicionalCardSupabaseStream ??=
                                          SupaFlow.client
                                              .from("inscricoes_atuais")
                                              .stream(primaryKey: ['perfil_id'])
                                              .eqOrNull(
                                                'perfil_id',
                                                currentUserUid,
                                              )
                                              .map((list) => list
                                                  .map((item) =>
                                                      InscricoesAtuaisRow(item))
                                                  .toList()),
                                  builder: (context, snapshot) {
                                    // Customize what your widget looks like when it's loading.
                                    if (!snapshot.hasData) {
                                      return Center(
                                        child: SizedBox(
                                          width: 50.0,
                                          height: 50.0,
                                          child: CircularProgressIndicator(
                                            valueColor:
                                                AlwaysStoppedAnimation<Color>(
                                              FlutterFlowTheme.of(context)
                                                  .primary,
                                            ),
                                          ),
                                        ),
                                      );
                                    }
                                    List<InscricoesAtuaisRow>
                                        condicionalCardInscricoesAtuaisRowList =
                                        snapshot.data!;

                                    final condicionalCardInscricoesAtuaisRow =
                                        condicionalCardInscricoesAtuaisRowList
                                                .isNotEmpty
                                            ? condicionalCardInscricoesAtuaisRowList
                                                .first
                                            : null;

                                    return Builder(
                                      builder: (context) {
                                        if (condicionalCardInscricoesAtuaisRow
                                                    ?.perfilId !=
                                                null &&
                                            condicionalCardInscricoesAtuaisRow
                                                    ?.perfilId !=
                                                '') {
                                          return Column(
                                            mainAxisSize: MainAxisSize.max,
                                            children: [
                                              Padding(
                                                padding: EdgeInsetsDirectional
                                                    .fromSTEB(
                                                        0.0, 32.0, 0.0, 0.0),
                                                child: Container(
                                                  decoration: BoxDecoration(
                                                    color: Color(0xFF18181B),
                                                    borderRadius:
                                                        BorderRadius.circular(
                                                            24.0),
                                                    border: Border.all(
                                                      color: Color(0xFF27272A),
                                                      width: 1.0,
                                                    ),
                                                  ),
                                                  child: Padding(
                                                    padding:
                                                        EdgeInsetsDirectional
                                                            .fromSTEB(
                                                                20.0,
                                                                24.0,
                                                                20.0,
                                                                24.0),
                                                    child: Column(
                                                      mainAxisSize:
                                                          MainAxisSize.max,
                                                      crossAxisAlignment:
                                                          CrossAxisAlignment
                                                              .start,
                                                      children: [
                                                        Padding(
                                                          padding:
                                                              EdgeInsetsDirectional
                                                                  .fromSTEB(
                                                                      0.0,
                                                                      0.0,
                                                                      0.0,
                                                                      12.0),
                                                          child: Column(
                                                            mainAxisSize:
                                                                MainAxisSize
                                                                    .max,
                                                            children: [
                                                              Align(
                                                                alignment:
                                                                    AlignmentDirectional(
                                                                        0.0,
                                                                        0.0),
                                                                child: Row(
                                                                  mainAxisSize:
                                                                      MainAxisSize
                                                                          .max,
                                                                  mainAxisAlignment:
                                                                      MainAxisAlignment
                                                                          .spaceBetween,
                                                                  children: [
                                                                    Row(
                                                                      mainAxisSize:
                                                                          MainAxisSize
                                                                              .max,
                                                                      mainAxisAlignment:
                                                                          MainAxisAlignment
                                                                              .start,
                                                                      children: [
                                                                        Padding(
                                                                          padding: EdgeInsetsDirectional.fromSTEB(
                                                                              0.0,
                                                                              0.0,
                                                                              8.0,
                                                                              0.0),
                                                                          child:
                                                                              Icon(
                                                                            Icons.directions_bus,
                                                                            color:
                                                                                Color(0xFF10B981),
                                                                            size:
                                                                                20.0,
                                                                          ),
                                                                        ),
                                                                        Padding(
                                                                          padding: EdgeInsetsDirectional.fromSTEB(
                                                                              6.0,
                                                                              0.0,
                                                                              0.0,
                                                                              0.0),
                                                                          child:
                                                                              Text(
                                                                            'IDA',
                                                                            style: FlutterFlowTheme.of(context).bodyMedium.override(
                                                                                  font: GoogleFonts.inter(
                                                                                    fontWeight: FontWeight.bold,
                                                                                    fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                  ),
                                                                                  color: Color(0xFF10B981),
                                                                                  fontSize: 16.0,
                                                                                  letterSpacing: 0.0,
                                                                                  fontWeight: FontWeight.bold,
                                                                                  fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                ),
                                                                          ),
                                                                        ),
                                                                      ],
                                                                    ),
                                                                    Align(
                                                                      alignment:
                                                                          AlignmentDirectional(
                                                                              1.0,
                                                                              0.0),
                                                                      child:
                                                                          Container(
                                                                        height:
                                                                            28.0,
                                                                        decoration:
                                                                            BoxDecoration(
                                                                          color:
                                                                              () {
                                                                            if ((String
                                                                                status) {
                                                                              return status == 'confirmado';
                                                                            }(getJsonField(
                                                                              functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow!.capacidadeTotal!),
                                                                              r'''$.status_ida''',
                                                                            ).toString())) {
                                                                              return Color(0xFF022C22);
                                                                            } else if ((String status) {
                                                                              return status == 'lista_espera';
                                                                            }(getJsonField(
                                                                              functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                              r'''$.status_ida''',
                                                                            ).toString())) {
                                                                              return Color(0xFF332B1D);
                                                                            } else {
                                                                              return Color(0xFF49515A);
                                                                            }
                                                                          }(),
                                                                          borderRadius:
                                                                              BorderRadius.circular(20.0),
                                                                          shape:
                                                                              BoxShape.rectangle,
                                                                          border:
                                                                              Border.all(
                                                                            color:
                                                                                () {
                                                                              if ((String status) {
                                                                                return status == 'confirmado';
                                                                              }(getJsonField(
                                                                                functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow!.capacidadeTotal!),
                                                                                r'''$.status_ida''',
                                                                              ).toString())) {
                                                                                return Color(0x5010B981);
                                                                              } else if ((String status) {
                                                                                return status == 'lista_espera';
                                                                              }(getJsonField(
                                                                                functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                                r'''$.status_ida''',
                                                                              ).toString())) {
                                                                                return Color(0xFF683E05);
                                                                              } else {
                                                                                return FlutterFlowTheme.of(context).alternate;
                                                                              }
                                                                            }(),
                                                                            width:
                                                                                1.0,
                                                                          ),
                                                                        ),
                                                                        child:
                                                                            Row(
                                                                          mainAxisSize:
                                                                              MainAxisSize.max,
                                                                          children: [
                                                                            if ((String
                                                                                status) {
                                                                              return status == 'confirmado';
                                                                            }(getJsonField(
                                                                              functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow!.capacidadeTotal!),
                                                                              r'''$.status_ida''',
                                                                            ).toString()))
                                                                              Align(
                                                                                alignment: AlignmentDirectional(0.0, 0.0),
                                                                                child: Padding(
                                                                                  padding: EdgeInsetsDirectional.fromSTEB(4.0, 0.0, 0.0, 0.0),
                                                                                  child: FaIcon(
                                                                                    FontAwesomeIcons.checkCircle,
                                                                                    color: Color(0xFF10B981),
                                                                                    size: 14.0,
                                                                                  ),
                                                                                ),
                                                                              ),
                                                                            Align(
                                                                              alignment: AlignmentDirectional(0.0, 0.0),
                                                                              child: Padding(
                                                                                padding: EdgeInsetsDirectional.fromSTEB(6.0, 0.0, 6.0, 0.0),
                                                                                child: Text(
                                                                                  () {
                                                                                    if ((String status) {
                                                                                      return status == 'cancelado';
                                                                                    }(getJsonField(
                                                                                      functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                                      r'''$.status_ida''',
                                                                                    ).toString())) {
                                                                                      return 'CANCELADO';
                                                                                    } else if ((String status) {
                                                                                      return status == 'lista_espera';
                                                                                    }(getJsonField(
                                                                                      functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                                      r'''$.status_ida''',
                                                                                    ).toString())) {
                                                                                      return 'LISTA DE ESPERA';
                                                                                    } else {
                                                                                      return 'CONFIRMADO';
                                                                                    }
                                                                                  }(),
                                                                                  textAlign: TextAlign.center,
                                                                                  style: FlutterFlowTheme.of(context).bodyMedium.override(
                                                                                        font: GoogleFonts.inter(
                                                                                          fontWeight: FontWeight.bold,
                                                                                          fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                        ),
                                                                                        color: () {
                                                                                          if ((String status) {
                                                                                            return status == 'cancelado';
                                                                                          }(getJsonField(
                                                                                            functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                                            r'''$.status_ida''',
                                                                                          ).toString())) {
                                                                                            return Color(0xFF959FA6);
                                                                                          } else if ((String status) {
                                                                                            return status == 'lista_espera';
                                                                                          }(getJsonField(
                                                                                            functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                                            r'''$.status_ida''',
                                                                                          ).toString())) {
                                                                                            return Color(0xFFF2B224);
                                                                                          } else {
                                                                                            return Color(0xFF10B981);
                                                                                          }
                                                                                        }(),
                                                                                        fontSize: 12.0,
                                                                                        letterSpacing: 0.0,
                                                                                        fontWeight: FontWeight.bold,
                                                                                        fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                      ),
                                                                                ),
                                                                              ),
                                                                            ),
                                                                          ],
                                                                        ),
                                                                      ),
                                                                    ),
                                                                  ],
                                                                ),
                                                              ),
                                                              if ((String
                                                                  status) {
                                                                return status !=
                                                                    'cancelado';
                                                              }(getJsonField(
                                                                functions.calcularPainelAoVivo(
                                                                    telaPrincipalInscricoesAtuaisRowList
                                                                        .toList(),
                                                                    currentUserUid,
                                                                    stackConfiguracaoOnibusRow
                                                                        .capacidadeTotal!),
                                                                r'''$.status_ida''',
                                                              ).toString()))
                                                                Column(
                                                                  mainAxisSize:
                                                                      MainAxisSize
                                                                          .max,
                                                                  children: [
                                                                    Align(
                                                                      alignment:
                                                                          AlignmentDirectional(
                                                                              -1.0,
                                                                              0.0),
                                                                      child:
                                                                          Container(
                                                                        decoration:
                                                                            BoxDecoration(),
                                                                        child:
                                                                            Visibility(
                                                                          visible:
                                                                              condicionalCardInscricoesAtuaisRow?.pontoEmbarqueIda != 'NULL',
                                                                          child:
                                                                              Padding(
                                                                            padding: EdgeInsetsDirectional.fromSTEB(
                                                                                0.0,
                                                                                24.0,
                                                                                0.0,
                                                                                4.0),
                                                                            child:
                                                                                Text(
                                                                              'SEU EMBARQUE:',
                                                                              style: FlutterFlowTheme.of(context).bodyMedium.override(
                                                                                    font: GoogleFonts.inter(
                                                                                      fontWeight: FontWeight.w500,
                                                                                      fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                    ),
                                                                                    color: Color(0xFFA1A1AA),
                                                                                    fontSize: 10.0,
                                                                                    letterSpacing: 1.5,
                                                                                    fontWeight: FontWeight.w500,
                                                                                    fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                  ),
                                                                            ),
                                                                          ),
                                                                        ),
                                                                      ),
                                                                    ),
                                                                    Container(
                                                                      decoration:
                                                                          BoxDecoration(),
                                                                      child:
                                                                          Padding(
                                                                        padding: EdgeInsetsDirectional.fromSTEB(
                                                                            0.0,
                                                                            12.0,
                                                                            0.0,
                                                                            0.0),
                                                                        child:
                                                                            Row(
                                                                          mainAxisSize:
                                                                              MainAxisSize.max,
                                                                          mainAxisAlignment:
                                                                              MainAxisAlignment.start,
                                                                          children: [
                                                                            Padding(
                                                                              padding: EdgeInsetsDirectional.fromSTEB(0.0, 0.0, 8.0, 0.0),
                                                                              child: Icon(
                                                                                Icons.location_on_outlined,
                                                                                color: () {
                                                                                  if ((String status) {
                                                                                    return status == 'confirmado';
                                                                                  }(getJsonField(
                                                                                    functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                                    r'''$.status_ida''',
                                                                                  ).toString())) {
                                                                                    return Color(0xFF10B981);
                                                                                  } else if ((String status) {
                                                                                    return status == 'lista_espera';
                                                                                  }(getJsonField(
                                                                                    functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                                    r'''$.status_ida''',
                                                                                  ).toString())) {
                                                                                    return Color(0xFFF2B224);
                                                                                  } else {
                                                                                    return Color(0xFF49515A);
                                                                                  }
                                                                                }(),
                                                                                size: 22.0,
                                                                              ),
                                                                            ),
                                                                            Text(
                                                                              (String textoIda) {
                                                                                return textoIda.isEmpty ? '' : textoIda[0].toUpperCase() + textoIda.substring(1).toLowerCase();
                                                                              }(condicionalCardInscricoesAtuaisRow!.pontoEmbarqueIda!),
                                                                              style: FlutterFlowTheme.of(context).bodyMedium.override(
                                                                                    font: GoogleFonts.inter(
                                                                                      fontWeight: FontWeight.bold,
                                                                                      fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                    ),
                                                                                    fontSize: 18.0,
                                                                                    letterSpacing: 0.0,
                                                                                    fontWeight: FontWeight.bold,
                                                                                    fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                  ),
                                                                            ),
                                                                          ],
                                                                        ),
                                                                      ),
                                                                    ),
                                                                    if (valueOrDefault<
                                                                            int>(
                                                                          getJsonField(
                                                                            functions.calcularPainelAoVivo(
                                                                                telaPrincipalInscricoesAtuaisRowList.toList(),
                                                                                currentUserUid,
                                                                                stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                            r'''$.posicao_ida''',
                                                                          ),
                                                                          0,
                                                                        ) >
                                                                        0)
                                                                      Align(
                                                                        alignment: AlignmentDirectional(
                                                                            -1.0,
                                                                            0.0),
                                                                        child:
                                                                            Padding(
                                                                          padding: EdgeInsetsDirectional.fromSTEB(
                                                                              0.0,
                                                                              12.0,
                                                                              0.0,
                                                                              0.0),
                                                                          child:
                                                                              Container(
                                                                            decoration:
                                                                                BoxDecoration(
                                                                              color: () {
                                                                                if ((String status) {
                                                                                  return status == 'confirmado';
                                                                                }(getJsonField(
                                                                                  functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                                  r'''$.status_ida''',
                                                                                ).toString())) {
                                                                                  return Color(0xFF022C22);
                                                                                } else if ((String status) {
                                                                                  return status == 'lista_espera';
                                                                                }(getJsonField(
                                                                                  functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                                  r'''$.status_ida''',
                                                                                ).toString())) {
                                                                                  return Color(0xFF332B1D);
                                                                                } else {
                                                                                  return Color(0xFF49515A);
                                                                                }
                                                                              }(),
                                                                              borderRadius: BorderRadius.circular(8.0),
                                                                              border: Border.all(
                                                                                color: () {
                                                                                  if ((String status) {
                                                                                    return status == 'confirmado';
                                                                                  }(getJsonField(
                                                                                    functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                                    r'''$.status_ida''',
                                                                                  ).toString())) {
                                                                                    return Color(0x5010B981);
                                                                                  } else if ((String status) {
                                                                                    return status == 'lista_espera';
                                                                                  }(getJsonField(
                                                                                    functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                                    r'''$.status_ida''',
                                                                                  ).toString())) {
                                                                                    return Color(0xFF683E05);
                                                                                  } else {
                                                                                    return FlutterFlowTheme.of(context).alternate;
                                                                                  }
                                                                                }(),
                                                                                width: 1.0,
                                                                              ),
                                                                            ),
                                                                            child:
                                                                                Padding(
                                                                              padding: EdgeInsetsDirectional.fromSTEB(6.0, 6.0, 6.0, 6.0),
                                                                              child: Text(
                                                                                '# Sua posi├º├úo: ${valueOrDefault<String>(
                                                                                  getJsonField(
                                                                                    functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                                    r'''$.posicao_ida''',
                                                                                  )?.toString(),
                                                                                  '0',
                                                                                )}',
                                                                                textAlign: TextAlign.start,
                                                                                style: FlutterFlowTheme.of(context).bodyMedium.override(
                                                                                      font: GoogleFonts.inter(
                                                                                        fontWeight: FontWeight.w500,
                                                                                        fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                      ),
                                                                                      color: (String status) {
                                                                                        return status == 'lista_espera';
                                                                                      }(getJsonField(
                                                                                        functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                                        r'''$.status_ida''',
                                                                                      ).toString())
                                                                                          ? Color(0xFFF2B224)
                                                                                          : Color(0xFF10B981),
                                                                                      fontSize: 12.0,
                                                                                      letterSpacing: 0.0,
                                                                                      fontWeight: FontWeight.w500,
                                                                                      fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                    ),
                                                                              ),
                                                                            ),
                                                                          ),
                                                                        ),
                                                                      ),
                                                                  ],
                                                                ),
                                                              Column(
                                                                mainAxisSize:
                                                                    MainAxisSize
                                                                        .max,
                                                                children: [
                                                                  Padding(
                                                                    padding: EdgeInsetsDirectional
                                                                        .fromSTEB(
                                                                            0.0,
                                                                            12.0,
                                                                            0.0,
                                                                            0.0),
                                                                    child: Row(
                                                                      mainAxisSize:
                                                                          MainAxisSize
                                                                              .max,
                                                                      mainAxisAlignment:
                                                                          MainAxisAlignment
                                                                              .spaceBetween,
                                                                      children: [
                                                                        Text(
                                                                          'Ocupa├º├úo do ├┤nibus:',
                                                                          style: FlutterFlowTheme.of(context)
                                                                              .bodyMedium
                                                                              .override(
                                                                                font: GoogleFonts.inter(
                                                                                  fontWeight: FlutterFlowTheme.of(context).bodyMedium.fontWeight,
                                                                                  fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                ),
                                                                                color: Color(0xFFA1A1AA),
                                                                                fontSize: 12.0,
                                                                                letterSpacing: 0.0,
                                                                                fontWeight: FlutterFlowTheme.of(context).bodyMedium.fontWeight,
                                                                                fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                              ),
                                                                        ),
                                                                        Text(
                                                                          '${valueOrDefault<String>(
                                                                            getJsonField(
                                                                              functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                              r'''$.ocupados_ida''',
                                                                            )?.toString(),
                                                                            '0',
                                                                          )}/${stackConfiguracaoOnibusRow.capacidadeTotal?.toString()}',
                                                                          style: FlutterFlowTheme.of(context)
                                                                              .bodyMedium
                                                                              .override(
                                                                                font: GoogleFonts.inter(
                                                                                  fontWeight: FontWeight.bold,
                                                                                  fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                ),
                                                                                color: Colors.white,
                                                                                fontSize: 12.0,
                                                                                letterSpacing: 0.0,
                                                                                fontWeight: FontWeight.bold,
                                                                                fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                              ),
                                                                        ),
                                                                      ],
                                                                    ),
                                                                  ),
                                                                  Padding(
                                                                    padding: EdgeInsetsDirectional
                                                                        .fromSTEB(
                                                                            0.0,
                                                                            10.0,
                                                                            0.0,
                                                                            0.0),
                                                                    child:
                                                                        LinearPercentIndicator(
                                                                      percent: valueOrDefault<
                                                                              double>(
                                                                            getJsonField(
                                                                              functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                              r'''$.ocupados_ida''',
                                                                            ),
                                                                            0.0,
                                                                          ) /
                                                                          valueOrDefault<
                                                                              double>(
                                                                            getJsonField(
                                                                              functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                              r'''$.capacidade''',
                                                                            ),
                                                                            0.0,
                                                                          ),
                                                                      lineHeight:
                                                                          8.0,
                                                                      animation:
                                                                          true,
                                                                      animateFromLastPercent:
                                                                          true,
                                                                      progressColor:
                                                                          Color(
                                                                              0xFFFBBF24),
                                                                      backgroundColor:
                                                                          Color(
                                                                              0xFF27272A),
                                                                      barRadius:
                                                                          Radius.circular(
                                                                              8.0),
                                                                      padding:
                                                                          EdgeInsets
                                                                              .zero,
                                                                    ),
                                                                  ),
                                                                  if (getJsonField(
                                                                        functions.calcularPainelAoVivo(
                                                                            telaPrincipalInscricoesAtuaisRowList.toList(),
                                                                            currentUserUid,
                                                                            stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                        r'''$.espera_ida''',
                                                                      ) >
                                                                      0)
                                                                    Align(
                                                                      alignment:
                                                                          AlignmentDirectional(
                                                                              1.0,
                                                                              0.0),
                                                                      child:
                                                                          Padding(
                                                                        padding: EdgeInsetsDirectional.fromSTEB(
                                                                            0.0,
                                                                            8.0,
                                                                            0.0,
                                                                            0.0),
                                                                        child:
                                                                            Text(
                                                                          '+ ${valueOrDefault<String>(
                                                                            getJsonField(
                                                                              functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                              r'''$.espera_ida''',
                                                                            )?.toString(),
                                                                            '0',
                                                                          )} pessoas esperando',
                                                                          style: FlutterFlowTheme.of(context)
                                                                              .bodyMedium
                                                                              .override(
                                                                                font: GoogleFonts.inter(
                                                                                  fontWeight: FontWeight.w500,
                                                                                  fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                ),
                                                                                color: Color(0xFFFBBF24),
                                                                                fontSize: 10.0,
                                                                                letterSpacing: 0.0,
                                                                                fontWeight: FontWeight.w500,
                                                                                fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                              ),
                                                                        ),
                                                                      ),
                                                                    ),
                                                                ],
                                                              ),
                                                            ],
                                                          ),
                                                        ),
                                                        StyledDivider(
                                                          thickness: 2.0,
                                                          color:
                                                              Color(0xFF27272A),
                                                          lineStyle:
                                                              DividerLineStyle
                                                                  .dotted,
                                                        ),
                                                        Padding(
                                                          padding:
                                                              EdgeInsetsDirectional
                                                                  .fromSTEB(
                                                                      0.0,
                                                                      12.0,
                                                                      0.0,
                                                                      0.0),
                                                          child: Column(
                                                            mainAxisSize:
                                                                MainAxisSize
                                                                    .max,
                                                            children: [
                                                              Align(
                                                                alignment:
                                                                    AlignmentDirectional(
                                                                        0.0,
                                                                        0.0),
                                                                child: Row(
                                                                  mainAxisSize:
                                                                      MainAxisSize
                                                                          .max,
                                                                  mainAxisAlignment:
                                                                      MainAxisAlignment
                                                                          .spaceBetween,
                                                                  children: [
                                                                    Row(
                                                                      mainAxisSize:
                                                                          MainAxisSize
                                                                              .max,
                                                                      mainAxisAlignment:
                                                                          MainAxisAlignment
                                                                              .start,
                                                                      children: [
                                                                        Padding(
                                                                          padding: EdgeInsetsDirectional.fromSTEB(
                                                                              0.0,
                                                                              0.0,
                                                                              8.0,
                                                                              0.0),
                                                                          child:
                                                                              Icon(
                                                                            Icons.directions_bus,
                                                                            color:
                                                                                Color(0xFF3B82F6),
                                                                            size:
                                                                                20.0,
                                                                          ),
                                                                        ),
                                                                        Padding(
                                                                          padding: EdgeInsetsDirectional.fromSTEB(
                                                                              6.0,
                                                                              0.0,
                                                                              0.0,
                                                                              0.0),
                                                                          child:
                                                                              Text(
                                                                            'VOLTA',
                                                                            style: FlutterFlowTheme.of(context).bodyMedium.override(
                                                                                  font: GoogleFonts.inter(
                                                                                    fontWeight: FontWeight.bold,
                                                                                    fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                  ),
                                                                                  color: Color(0xFF3B82F6),
                                                                                  fontSize: 16.0,
                                                                                  letterSpacing: 0.0,
                                                                                  fontWeight: FontWeight.bold,
                                                                                  fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                ),
                                                                          ),
                                                                        ),
                                                                      ],
                                                                    ),
                                                                    Align(
                                                                      alignment:
                                                                          AlignmentDirectional(
                                                                              1.0,
                                                                              0.0),
                                                                      child:
                                                                          Container(
                                                                        height:
                                                                            28.0,
                                                                        decoration:
                                                                            BoxDecoration(
                                                                          color:
                                                                              () {
                                                                            if ((String
                                                                                status) {
                                                                              return status == 'confirmado';
                                                                            }(getJsonField(
                                                                              functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                              r'''$.status_volta''',
                                                                            ).toString())) {
                                                                              return Color(0xFF022C22);
                                                                            } else if ((String status) {
                                                                              return status == 'lista_espera';
                                                                            }(getJsonField(
                                                                              functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                              r'''$.status_volta''',
                                                                            ).toString())) {
                                                                              return Color(0xFF332B1D);
                                                                            } else {
                                                                              return Color(0xFF49515A);
                                                                            }
                                                                          }(),
                                                                          borderRadius:
                                                                              BorderRadius.circular(20.0),
                                                                          shape:
                                                                              BoxShape.rectangle,
                                                                          border:
                                                                              Border.all(
                                                                            color:
                                                                                () {
                                                                              if ((String status) {
                                                                                return status == 'confirmado';
                                                                              }(getJsonField(
                                                                                functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                                r'''$.status_volta''',
                                                                              ).toString())) {
                                                                                return Color(0x5010B981);
                                                                              } else if ((String status) {
                                                                                return status == 'lista_espera';
                                                                              }(getJsonField(
                                                                                functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                                r'''$.status_volta''',
                                                                              ).toString())) {
                                                                                return Color(0xFF683E05);
                                                                              } else {
                                                                                return FlutterFlowTheme.of(context).alternate;
                                                                              }
                                                                            }(),
                                                                            width:
                                                                                1.0,
                                                                          ),
                                                                        ),
                                                                        child:
                                                                            Row(
                                                                          mainAxisSize:
                                                                              MainAxisSize.max,
                                                                          children: [
                                                                            if ((String
                                                                                status) {
                                                                              return status == 'confirmado';
                                                                            }(getJsonField(
                                                                              functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                              r'''$.status_volta''',
                                                                            ).toString()))
                                                                              Align(
                                                                                alignment: AlignmentDirectional(0.0, 0.0),
                                                                                child: Padding(
                                                                                  padding: EdgeInsetsDirectional.fromSTEB(4.0, 0.0, 0.0, 0.0),
                                                                                  child: FaIcon(
                                                                                    FontAwesomeIcons.checkCircle,
                                                                                    color: Color(0xFF10B981),
                                                                                    size: 14.0,
                                                                                  ),
                                                                                ),
                                                                              ),
                                                                            Align(
                                                                              alignment: AlignmentDirectional(0.0, 0.0),
                                                                              child: Padding(
                                                                                padding: EdgeInsetsDirectional.fromSTEB(6.0, 0.0, 6.0, 0.0),
                                                                                child: Text(
                                                                                  () {
                                                                                    if ((String status) {
                                                                                      return status == 'cancelado';
                                                                                    }(getJsonField(
                                                                                      functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                                      r'''$.status_volta''',
                                                                                    ).toString())) {
                                                                                      return 'CANCELADO';
                                                                                    } else if ((String status) {
                                                                                      return status == 'lista_espera';
                                                                                    }(getJsonField(
                                                                                      functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                                      r'''$.status_volta''',
                                                                                    ).toString())) {
                                                                                      return 'LISTA DE ESPERA';
                                                                                    } else {
                                                                                      return 'CONFIRMADO';
                                                                                    }
                                                                                  }(),
                                                                                  textAlign: TextAlign.center,
                                                                                  style: FlutterFlowTheme.of(context).bodyMedium.override(
                                                                                        font: GoogleFonts.inter(
                                                                                          fontWeight: FontWeight.bold,
                                                                                          fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                        ),
                                                                                        color: () {
                                                                                          if ((String status) {
                                                                                            return status == 'cancelado';
                                                                                          }(getJsonField(
                                                                                            functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                                            r'''$.status_volta''',
                                                                                          ).toString())) {
                                                                                            return Color(0xFF959FA6);
                                                                                          } else if ((String status) {
                                                                                            return status == 'lista_espera';
                                                                                          }(getJsonField(
                                                                                            functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                                            r'''$.status_volta''',
                                                                                          ).toString())) {
                                                                                            return Color(0xFFF2B224);
                                                                                          } else {
                                                                                            return Color(0xFF10B981);
                                                                                          }
                                                                                        }(),
                                                                                        fontSize: 12.0,
                                                                                        letterSpacing: 0.0,
                                                                                        fontWeight: FontWeight.bold,
                                                                                        fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                      ),
                                                                                ),
                                                                              ),
                                                                            ),
                                                                          ],
                                                                        ),
                                                                      ),
                                                                    ),
                                                                  ],
                                                                ),
                                                              ),
                                                              if ((String
                                                                  status) {
                                                                return status !=
                                                                    'cancelado';
                                                              }(getJsonField(
                                                                functions.calcularPainelAoVivo(
                                                                    telaPrincipalInscricoesAtuaisRowList
                                                                        .toList(),
                                                                    currentUserUid,
                                                                    stackConfiguracaoOnibusRow
                                                                        .capacidadeTotal!),
                                                                r'''$.status_volta''',
                                                              ).toString()))
                                                                Column(
                                                                  mainAxisSize:
                                                                      MainAxisSize
                                                                          .max,
                                                                  children: [
                                                                    Align(
                                                                      alignment:
                                                                          AlignmentDirectional(
                                                                              -1.0,
                                                                              0.0),
                                                                      child:
                                                                          Padding(
                                                                        padding: EdgeInsetsDirectional.fromSTEB(
                                                                            0.0,
                                                                            24.0,
                                                                            0.0,
                                                                            4.0),
                                                                        child:
                                                                            Text(
                                                                          'SEU EMBARQUE:',
                                                                          style: FlutterFlowTheme.of(context)
                                                                              .bodyMedium
                                                                              .override(
                                                                                font: GoogleFonts.inter(
                                                                                  fontWeight: FontWeight.w500,
                                                                                  fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                ),
                                                                                color: Color(0xFFA1A1AA),
                                                                                fontSize: 10.0,
                                                                                letterSpacing: 1.5,
                                                                                fontWeight: FontWeight.w500,
                                                                                fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                              ),
                                                                        ),
                                                                      ),
                                                                    ),
                                                                    Padding(
                                                                      padding: EdgeInsetsDirectional.fromSTEB(
                                                                          0.0,
                                                                          12.0,
                                                                          0.0,
                                                                          0.0),
                                                                      child:
                                                                          Row(
                                                                        mainAxisSize:
                                                                            MainAxisSize.max,
                                                                        mainAxisAlignment:
                                                                            MainAxisAlignment.start,
                                                                        children: [
                                                                          Padding(
                                                                            padding: EdgeInsetsDirectional.fromSTEB(
                                                                                0.0,
                                                                                0.0,
                                                                                8.0,
                                                                                0.0),
                                                                            child:
                                                                                Icon(
                                                                              Icons.location_on_outlined,
                                                                              color: () {
                                                                                if ((String status) {
                                                                                  return status == 'confirmado';
                                                                                }(getJsonField(
                                                                                  functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                                  r'''$.status_volta''',
                                                                                ).toString())) {
                                                                                  return Color(0xFF10B981);
                                                                                } else if ((String status) {
                                                                                  return status == 'lista_espera';
                                                                                }(getJsonField(
                                                                                  functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                                  r'''$.status_volta''',
                                                                                ).toString())) {
                                                                                  return Color(0xFFF2B224);
                                                                                } else {
                                                                                  return Color(0xFF49515A);
                                                                                }
                                                                              }(),
                                                                              size: 22.0,
                                                                            ),
                                                                          ),
                                                                          Text(
                                                                            (String
                                                                                textoVolta) {
                                                                              return textoVolta.isEmpty ? '' : textoVolta[0].toUpperCase() + textoVolta.substring(1).toLowerCase();
                                                                            }(condicionalCardInscricoesAtuaisRow!.pontoEmbarqueVolta!),
                                                                            style: FlutterFlowTheme.of(context).bodyMedium.override(
                                                                                  font: GoogleFonts.inter(
                                                                                    fontWeight: FontWeight.bold,
                                                                                    fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                  ),
                                                                                  fontSize: 18.0,
                                                                                  letterSpacing: 0.0,
                                                                                  fontWeight: FontWeight.bold,
                                                                                  fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                ),
                                                                          ),
                                                                        ],
                                                                      ),
                                                                    ),
                                                                    if (valueOrDefault<
                                                                            int>(
                                                                          getJsonField(
                                                                            functions.calcularPainelAoVivo(
                                                                                telaPrincipalInscricoesAtuaisRowList.toList(),
                                                                                currentUserUid,
                                                                                stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                            r'''$.posicao_ida''',
                                                                          ),
                                                                          0,
                                                                        ) >
                                                                        0)
                                                                      Align(
                                                                        alignment: AlignmentDirectional(
                                                                            -1.0,
                                                                            0.0),
                                                                        child:
                                                                            Padding(
                                                                          padding: EdgeInsetsDirectional.fromSTEB(
                                                                              0.0,
                                                                              12.0,
                                                                              0.0,
                                                                              0.0),
                                                                          child:
                                                                              Container(
                                                                            decoration:
                                                                                BoxDecoration(
                                                                              color: () {
                                                                                if ((String status) {
                                                                                  return status == 'confirmado';
                                                                                }(valueOrDefault<String>(
                                                                                  getJsonField(
                                                                                    functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                                    r'''$.status_volta''',
                                                                                  )?.toString(),
                                                                                  '0',
                                                                                ))) {
                                                                                  return Color(0xFF022C22);
                                                                                } else if ((String status) {
                                                                                  return status == 'lista_espera';
                                                                                }(valueOrDefault<String>(
                                                                                  getJsonField(
                                                                                    functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                                    r'''$.status_volta''',
                                                                                  )?.toString(),
                                                                                  '0',
                                                                                ))) {
                                                                                  return Color(0xFF332B1D);
                                                                                } else {
                                                                                  return Color(0xFF49515A);
                                                                                }
                                                                              }(),
                                                                              borderRadius: BorderRadius.circular(8.0),
                                                                              border: Border.all(
                                                                                color: () {
                                                                                  if ((String status) {
                                                                                    return status == 'confirmado';
                                                                                  }(getJsonField(
                                                                                    functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                                    r'''$.status_volta''',
                                                                                  ).toString())) {
                                                                                    return Color(0x5010B981);
                                                                                  } else if ((String status) {
                                                                                    return status == 'lista_espera';
                                                                                  }(getJsonField(
                                                                                    functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                                    r'''$.status_volta''',
                                                                                  ).toString())) {
                                                                                    return Color(0xFF683E05);
                                                                                  } else {
                                                                                    return FlutterFlowTheme.of(context).alternate;
                                                                                  }
                                                                                }(),
                                                                                width: 1.0,
                                                                              ),
                                                                            ),
                                                                            child:
                                                                                Padding(
                                                                              padding: EdgeInsetsDirectional.fromSTEB(6.0, 6.0, 6.0, 6.0),
                                                                              child: Text(
                                                                                '# Sua posi├º├úo: ${valueOrDefault<String>(
                                                                                  getJsonField(
                                                                                    functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                                    r'''$.posicao_volta''',
                                                                                  )?.toString(),
                                                                                  '0',
                                                                                )}',
                                                                                textAlign: TextAlign.start,
                                                                                style: FlutterFlowTheme.of(context).bodyMedium.override(
                                                                                      font: GoogleFonts.inter(
                                                                                        fontWeight: FontWeight.w500,
                                                                                        fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                      ),
                                                                                      color: (String status) {
                                                                                        return status == 'lista_espera';
                                                                                      }(getJsonField(
                                                                                        functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                                        r'''$.status_volta''',
                                                                                      ).toString())
                                                                                          ? Color(0xFFF2B224)
                                                                                          : Color(0xFF10B981),
                                                                                      fontSize: 12.0,
                                                                                      letterSpacing: 0.0,
                                                                                      fontWeight: FontWeight.w500,
                                                                                      fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                    ),
                                                                              ),
                                                                            ),
                                                                          ),
                                                                        ),
                                                                      ),
                                                                  ],
                                                                ),
                                                              Column(
                                                                mainAxisSize:
                                                                    MainAxisSize
                                                                        .max,
                                                                children: [
                                                                  Padding(
                                                                    padding: EdgeInsetsDirectional
                                                                        .fromSTEB(
                                                                            0.0,
                                                                            12.0,
                                                                            0.0,
                                                                            0.0),
                                                                    child: Row(
                                                                      mainAxisSize:
                                                                          MainAxisSize
                                                                              .max,
                                                                      mainAxisAlignment:
                                                                          MainAxisAlignment
                                                                              .spaceBetween,
                                                                      children: [
                                                                        Text(
                                                                          'Ocupa├º├úo do ├┤nibus:',
                                                                          style: FlutterFlowTheme.of(context)
                                                                              .bodyMedium
                                                                              .override(
                                                                                font: GoogleFonts.inter(
                                                                                  fontWeight: FlutterFlowTheme.of(context).bodyMedium.fontWeight,
                                                                                  fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                ),
                                                                                color: Color(0xFFA1A1AA),
                                                                                fontSize: 12.0,
                                                                                letterSpacing: 0.0,
                                                                                fontWeight: FlutterFlowTheme.of(context).bodyMedium.fontWeight,
                                                                                fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                              ),
                                                                        ),
                                                                        Text(
                                                                          '${valueOrDefault<String>(
                                                                            getJsonField(
                                                                              functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                              r'''$.ocupados_volta''',
                                                                            )?.toString(),
                                                                            '0',
                                                                          )}/${stackConfiguracaoOnibusRow.capacidadeTotal?.toString()}',
                                                                          style: FlutterFlowTheme.of(context)
                                                                              .bodyMedium
                                                                              .override(
                                                                                font: GoogleFonts.inter(
                                                                                  fontWeight: FontWeight.bold,
                                                                                  fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                ),
                                                                                color: Colors.white,
                                                                                fontSize: 12.0,
                                                                                letterSpacing: 0.0,
                                                                                fontWeight: FontWeight.bold,
                                                                                fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                              ),
                                                                        ),
                                                                      ],
                                                                    ),
                                                                  ),
                                                                  Padding(
                                                                    padding: EdgeInsetsDirectional
                                                                        .fromSTEB(
                                                                            0.0,
                                                                            10.0,
                                                                            0.0,
                                                                            0.0),
                                                                    child:
                                                                        LinearPercentIndicator(
                                                                      percent: valueOrDefault<
                                                                              double>(
                                                                            getJsonField(
                                                                              functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                              r'''$.ocupados_volta''',
                                                                            ),
                                                                            0.0,
                                                                          ) /
                                                                          valueOrDefault<
                                                                              double>(
                                                                            getJsonField(
                                                                              functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                              r'''$.capacidade''',
                                                                            ),
                                                                            0.0,
                                                                          ),
                                                                      lineHeight:
                                                                          8.0,
                                                                      animation:
                                                                          true,
                                                                      animateFromLastPercent:
                                                                          true,
                                                                      progressColor:
                                                                          Color(
                                                                              0xFFFBBF24),
                                                                      backgroundColor:
                                                                          Color(
                                                                              0xFF27272A),
                                                                      barRadius:
                                                                          Radius.circular(
                                                                              8.0),
                                                                      padding:
                                                                          EdgeInsets
                                                                              .zero,
                                                                    ),
                                                                  ),
                                                                  if (getJsonField(
                                                                        functions.calcularPainelAoVivo(
                                                                            telaPrincipalInscricoesAtuaisRowList.toList(),
                                                                            currentUserUid,
                                                                            stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                        r'''$.espera_volta''',
                                                                      ) >
                                                                      0)
                                                                    Align(
                                                                      alignment:
                                                                          AlignmentDirectional(
                                                                              1.0,
                                                                              0.0),
                                                                      child:
                                                                          Padding(
                                                                        padding: EdgeInsetsDirectional.fromSTEB(
                                                                            0.0,
                                                                            8.0,
                                                                            0.0,
                                                                            0.0),
                                                                        child:
                                                                            Text(
                                                                          '+ ${valueOrDefault<String>(
                                                                            getJsonField(
                                                                              functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                              r'''$.espera_volta''',
                                                                            )?.toString(),
                                                                            '0',
                                                                          )} pessoas esperando',
                                                                          style: FlutterFlowTheme.of(context)
                                                                              .bodyMedium
                                                                              .override(
                                                                                font: GoogleFonts.inter(
                                                                                  fontWeight: FontWeight.w500,
                                                                                  fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                ),
                                                                                color: Color(0xFFFBBF24),
                                                                                fontSize: 10.0,
                                                                                letterSpacing: 0.0,
                                                                                fontWeight: FontWeight.w500,
                                                                                fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                              ),
                                                                        ),
                                                                      ),
                                                                    ),
                                                                ],
                                                              ),
                                                            ],
                                                          ),
                                                        ),
                                                      ],
                                                    ),
                                                  ),
                                                ),
                                              ),
                                              Opacity(
                                                opacity: (String statusIda,
                                                            String
                                                                statusVolta) {
                                                  return (statusIda ==
                                                              'cancelado' ||
                                                          statusIda ==
                                                              'nenhum') &&
                                                      (statusVolta ==
                                                              'cancelado' ||
                                                          statusVolta ==
                                                              'nenhum');
                                                }(
                                                        getJsonField(
                                                          functions.calcularPainelAoVivo(
                                                              telaPrincipalInscricoesAtuaisRowList
                                                                  .toList(),
                                                              currentUserUid,
                                                              stackConfiguracaoOnibusRow
                                                                  .capacidadeTotal!),
                                                          r'''$.status_ida''',
                                                        ).toString(),
                                                        getJsonField(
                                                          functions.calcularPainelAoVivo(
                                                              telaPrincipalInscricoesAtuaisRowList
                                                                  .toList(),
                                                              currentUserUid,
                                                              stackConfiguracaoOnibusRow
                                                                  .capacidadeTotal!),
                                                          r'''$.status_volta''',
                                                        ).toString())
                                                    ? 0.5
                                                    : 1.0,
                                                child: Padding(
                                                  padding: EdgeInsetsDirectional
                                                      .fromSTEB(
                                                          0.0, 24.0, 0.0, 0.0),
                                                  child: InkWell(
                                                    splashColor:
                                                        Colors.transparent,
                                                    focusColor:
                                                        Colors.transparent,
                                                    hoverColor:
                                                        Colors.transparent,
                                                    highlightColor:
                                                        Colors.transparent,
                                                    onTap: () async {
                                                      if ((String statusIda,
                                                              String
                                                                  statusVolta) {
                                                        return (statusIda ==
                                                                    'cancelado' ||
                                                                statusIda ==
                                                                    'nenhum') &&
                                                            (statusVolta ==
                                                                    'cancelado' ||
                                                                statusVolta ==
                                                                    'nenhum');
                                                      }(
                                                          getJsonField(
                                                            functions.calcularPainelAoVivo(
                                                                telaPrincipalInscricoesAtuaisRowList
                                                                    .toList(),
                                                                currentUserUid,
                                                                stackConfiguracaoOnibusRow
                                                                    .capacidadeTotal!),
                                                            r'''$.status_ida''',
                                                          ).toString(),
                                                          getJsonField(
                                                            functions.calcularPainelAoVivo(
                                                                telaPrincipalInscricoesAtuaisRowList
                                                                    .toList(),
                                                                currentUserUid,
                                                                stackConfiguracaoOnibusRow
                                                                    .capacidadeTotal!),
                                                            r'''$.status_volta''',
                                                          ).toString())) {
                                                        ScaffoldMessenger.of(
                                                                context)
                                                            .showSnackBar(
                                                          SnackBar(
                                                            content: Text(
                                                              'Voc├¬ n├úo tem reservas ativas para gerenciar.',
                                                              style: TextStyle(
                                                                color: FlutterFlowTheme.of(
                                                                        context)
                                                                    .primaryText,
                                                                fontWeight:
                                                                    FontWeight
                                                                        .bold,
                                                                fontSize: 16.0,
                                                              ),
                                                              textAlign:
                                                                  TextAlign
                                                                      .center,
                                                            ),
                                                            duration: Duration(
                                                                milliseconds:
                                                                    4000),
                                                            backgroundColor:
                                                                FlutterFlowTheme.of(
                                                                        context)
                                                                    .error,
                                                          ),
                                                        );
                                                      } else {
                                                        await showModalBottomSheet(
                                                          isScrollControlled:
                                                              true,
                                                          backgroundColor:
                                                              Colors
                                                                  .transparent,
                                                          enableDrag: false,
                                                          context: context,
                                                          builder: (context) {
                                                            return GestureDetector(
                                                              onTap: () {
                                                                FocusScope.of(
                                                                        context)
                                                                    .unfocus();
                                                                FocusManager
                                                                    .instance
                                                                    .primaryFocus
                                                                    ?.unfocus();
                                                              },
                                                              child: Padding(
                                                                padding: MediaQuery
                                                                    .viewInsetsOf(
                                                                        context),
                                                                child:
                                                                    FormularioGerenciarWidget(
                                                                  idaSalva:
                                                                      valueOrDefault<
                                                                          String>(
                                                                    condicionalCardInscricoesAtuaisRow
                                                                        ?.pontoEmbarqueIda,
                                                                    'Cancelado.',
                                                                  ),
                                                                  voltaSalva:
                                                                      valueOrDefault<
                                                                          String>(
                                                                    condicionalCardInscricoesAtuaisRow
                                                                        ?.pontoEmbarqueVolta,
                                                                    'Cancelado.',
                                                                  ),
                                                                  statusIda:
                                                                      condicionalCardInscricoesAtuaisRow!
                                                                          .statusVagaIda!,
                                                                  statusVolta:
                                                                      condicionalCardInscricoesAtuaisRow
                                                                          .statusVagaVolta!,
                                                                ),
                                                              ),
                                                            );
                                                          },
                                                        ).then((value) =>
                                                            safeSetState(
                                                                () {}));
                                                      }
                                                    },
                                                    child: Container(
                                                      height: 56.0,
                                                      decoration: BoxDecoration(
                                                        color:
                                                            Color(0xFF18181B),
                                                        borderRadius:
                                                            BorderRadius
                                                                .circular(16.0),
                                                        border: Border.all(
                                                          width: 1.0,
                                                        ),
                                                      ),
                                                      child: Padding(
                                                        padding:
                                                            EdgeInsetsDirectional
                                                                .fromSTEB(
                                                                    20.0,
                                                                    0.0,
                                                                    20.0,
                                                                    0.0),
                                                        child: Row(
                                                          mainAxisSize:
                                                              MainAxisSize.max,
                                                          mainAxisAlignment:
                                                              MainAxisAlignment
                                                                  .spaceBetween,
                                                          children: [
                                                            Row(
                                                              mainAxisSize:
                                                                  MainAxisSize
                                                                      .max,
                                                              mainAxisAlignment:
                                                                  MainAxisAlignment
                                                                      .start,
                                                              children: [
                                                                Padding(
                                                                  padding: EdgeInsetsDirectional
                                                                      .fromSTEB(
                                                                          0.0,
                                                                          0.0,
                                                                          12.0,
                                                                          0.0),
                                                                  child: Icon(
                                                                    Icons
                                                                        .tune_rounded,
                                                                    color: Color(
                                                                        0xFF10B981),
                                                                    size: 20.0,
                                                                  ),
                                                                ),
                                                                Align(
                                                                  alignment:
                                                                      AlignmentDirectional(
                                                                          0.0,
                                                                          0.0),
                                                                  child: Text(
                                                                    'GERENCIAR OU CANCELAR',
                                                                    style: FlutterFlowTheme.of(
                                                                            context)
                                                                        .bodyMedium
                                                                        .override(
                                                                          font:
                                                                              GoogleFonts.inter(
                                                                            fontWeight:
                                                                                FontWeight.bold,
                                                                            fontStyle:
                                                                                FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                          ),
                                                                          letterSpacing:
                                                                              0.0,
                                                                          fontWeight:
                                                                              FontWeight.bold,
                                                                          fontStyle: FlutterFlowTheme.of(context)
                                                                              .bodyMedium
                                                                              .fontStyle,
                                                                        ),
                                                                  ),
                                                                ),
                                                              ],
                                                            ),
                                                            Icon(
                                                              Icons
                                                                  .chevron_right,
                                                              color: Color(
                                                                  0xFF52525B),
                                                              size: 20.0,
                                                            ),
                                                          ],
                                                        ),
                                                      ),
                                                    ),
                                                  ),
                                                ),
                                              ),
                                            ],
                                          );
                                        } else if ((stackConfiguracaoOnibusRow
                                                    ?.statusManual ==
                                                'forcar_aberto') ||
                                            (FFAppState().isAberto == true)) {
                                          return Column(
                                            mainAxisSize: MainAxisSize.max,
                                            children: [
                                              Padding(
                                                padding: EdgeInsetsDirectional
                                                    .fromSTEB(
                                                        0.0, 32.0, 0.0, 0.0),
                                                child: Container(
                                                  decoration: BoxDecoration(
                                                    color: Color(0xFF18181B),
                                                    borderRadius:
                                                        BorderRadius.circular(
                                                            24.0),
                                                    border: Border.all(
                                                      color: Color(0xFF27272A),
                                                      width: 1.0,
                                                    ),
                                                  ),
                                                  child: Padding(
                                                    padding:
                                                        EdgeInsetsDirectional
                                                            .fromSTEB(
                                                                20.0,
                                                                24.0,
                                                                20.0,
                                                                24.0),
                                                    child: Column(
                                                      mainAxisSize:
                                                          MainAxisSize.max,
                                                      crossAxisAlignment:
                                                          CrossAxisAlignment
                                                              .start,
                                                      children: [
                                                        Padding(
                                                          padding:
                                                              EdgeInsetsDirectional
                                                                  .fromSTEB(
                                                                      0.0,
                                                                      0.0,
                                                                      0.0,
                                                                      12.0),
                                                          child: Column(
                                                            mainAxisSize:
                                                                MainAxisSize
                                                                    .max,
                                                            children: [
                                                              Align(
                                                                alignment:
                                                                    AlignmentDirectional(
                                                                        0.0,
                                                                        0.0),
                                                                child: Row(
                                                                  mainAxisSize:
                                                                      MainAxisSize
                                                                          .max,
                                                                  mainAxisAlignment:
                                                                      MainAxisAlignment
                                                                          .spaceBetween,
                                                                  children: [
                                                                    Row(
                                                                      mainAxisSize:
                                                                          MainAxisSize
                                                                              .max,
                                                                      mainAxisAlignment:
                                                                          MainAxisAlignment
                                                                              .start,
                                                                      children: [
                                                                        Padding(
                                                                          padding: EdgeInsetsDirectional.fromSTEB(
                                                                              0.0,
                                                                              0.0,
                                                                              8.0,
                                                                              0.0),
                                                                          child:
                                                                              Icon(
                                                                            Icons.directions_bus,
                                                                            color:
                                                                                Color(0xFF10B981),
                                                                            size:
                                                                                20.0,
                                                                          ),
                                                                        ),
                                                                        Padding(
                                                                          padding: EdgeInsetsDirectional.fromSTEB(
                                                                              6.0,
                                                                              0.0,
                                                                              0.0,
                                                                              0.0),
                                                                          child:
                                                                              Text(
                                                                            'IDA',
                                                                            style: FlutterFlowTheme.of(context).bodyMedium.override(
                                                                                  font: GoogleFonts.inter(
                                                                                    fontWeight: FontWeight.bold,
                                                                                    fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                  ),
                                                                                  color: Color(0xFF10B981),
                                                                                  fontSize: 16.0,
                                                                                  letterSpacing: 0.0,
                                                                                  fontWeight: FontWeight.bold,
                                                                                  fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                ),
                                                                          ),
                                                                        ),
                                                                      ],
                                                                    ),
                                                                  ],
                                                                ),
                                                              ),
                                                              Align(
                                                                alignment:
                                                                    AlignmentDirectional(
                                                                        -1.0,
                                                                        0.0),
                                                                child: Padding(
                                                                  padding: EdgeInsetsDirectional
                                                                      .fromSTEB(
                                                                          0.0,
                                                                          24.0,
                                                                          0.0,
                                                                          4.0),
                                                                  child: Text(
                                                                    'Aguardando confirma├º├úo.',
                                                                    style: FlutterFlowTheme.of(
                                                                            context)
                                                                        .bodyMedium
                                                                        .override(
                                                                          font:
                                                                              GoogleFonts.inter(
                                                                            fontWeight:
                                                                                FontWeight.w500,
                                                                            fontStyle:
                                                                                FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                          ),
                                                                          color:
                                                                              Color(0xFFA1A1AA),
                                                                          fontSize:
                                                                              14.0,
                                                                          letterSpacing:
                                                                              1.5,
                                                                          fontWeight:
                                                                              FontWeight.w500,
                                                                          fontStyle: FlutterFlowTheme.of(context)
                                                                              .bodyMedium
                                                                              .fontStyle,
                                                                        ),
                                                                  ),
                                                                ),
                                                              ),
                                                              Column(
                                                                mainAxisSize:
                                                                    MainAxisSize
                                                                        .max,
                                                                children: [
                                                                  Padding(
                                                                    padding: EdgeInsetsDirectional
                                                                        .fromSTEB(
                                                                            0.0,
                                                                            12.0,
                                                                            0.0,
                                                                            0.0),
                                                                    child: Row(
                                                                      mainAxisSize:
                                                                          MainAxisSize
                                                                              .max,
                                                                      mainAxisAlignment:
                                                                          MainAxisAlignment
                                                                              .spaceBetween,
                                                                      children: [
                                                                        Text(
                                                                          'Ocupa├º├úo do ├┤nibus:',
                                                                          style: FlutterFlowTheme.of(context)
                                                                              .bodyMedium
                                                                              .override(
                                                                                font: GoogleFonts.inter(
                                                                                  fontWeight: FlutterFlowTheme.of(context).bodyMedium.fontWeight,
                                                                                  fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                ),
                                                                                color: Color(0xFFA1A1AA),
                                                                                fontSize: 12.0,
                                                                                letterSpacing: 0.0,
                                                                                fontWeight: FlutterFlowTheme.of(context).bodyMedium.fontWeight,
                                                                                fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                              ),
                                                                        ),
                                                                        Text(
                                                                          '${valueOrDefault<String>(
                                                                            getJsonField(
                                                                              functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow!.capacidadeTotal!),
                                                                              r'''$.ocupados_ida''',
                                                                            )?.toString(),
                                                                            '0',
                                                                          )}/${stackConfiguracaoOnibusRow.capacidadeTotal?.toString()}',
                                                                          style: FlutterFlowTheme.of(context)
                                                                              .bodyMedium
                                                                              .override(
                                                                                font: GoogleFonts.inter(
                                                                                  fontWeight: FontWeight.bold,
                                                                                  fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                ),
                                                                                color: Colors.white,
                                                                                fontSize: 12.0,
                                                                                letterSpacing: 0.0,
                                                                                fontWeight: FontWeight.bold,
                                                                                fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                              ),
                                                                        ),
                                                                      ],
                                                                    ),
                                                                  ),
                                                                  Padding(
                                                                    padding: EdgeInsetsDirectional
                                                                        .fromSTEB(
                                                                            0.0,
                                                                            10.0,
                                                                            0.0,
                                                                            0.0),
                                                                    child:
                                                                        LinearPercentIndicator(
                                                                      percent: valueOrDefault<
                                                                              double>(
                                                                            getJsonField(
                                                                              functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                              r'''$.ocupados_ida''',
                                                                            ),
                                                                            0.0,
                                                                          ) /
                                                                          valueOrDefault<
                                                                              double>(
                                                                            getJsonField(
                                                                              functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                              r'''$.capacidade''',
                                                                            ),
                                                                            0.0,
                                                                          ),
                                                                      lineHeight:
                                                                          8.0,
                                                                      animation:
                                                                          true,
                                                                      animateFromLastPercent:
                                                                          true,
                                                                      progressColor:
                                                                          Color(
                                                                              0xFFFBBF24),
                                                                      backgroundColor:
                                                                          Color(
                                                                              0xFF27272A),
                                                                      barRadius:
                                                                          Radius.circular(
                                                                              8.0),
                                                                      padding:
                                                                          EdgeInsets
                                                                              .zero,
                                                                    ),
                                                                  ),
                                                                  if (getJsonField(
                                                                        functions.calcularPainelAoVivo(
                                                                            telaPrincipalInscricoesAtuaisRowList.toList(),
                                                                            currentUserUid,
                                                                            stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                        r'''$.espera_ida''',
                                                                      ) >
                                                                      0)
                                                                    Align(
                                                                      alignment:
                                                                          AlignmentDirectional(
                                                                              1.0,
                                                                              0.0),
                                                                      child:
                                                                          Padding(
                                                                        padding: EdgeInsetsDirectional.fromSTEB(
                                                                            0.0,
                                                                            8.0,
                                                                            0.0,
                                                                            0.0),
                                                                        child:
                                                                            Text(
                                                                          '+ ${valueOrDefault<String>(
                                                                            getJsonField(
                                                                              functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                              r'''$.espera_ida''',
                                                                            )?.toString(),
                                                                            '0',
                                                                          )} pessoas esperando',
                                                                          style: FlutterFlowTheme.of(context)
                                                                              .bodyMedium
                                                                              .override(
                                                                                font: GoogleFonts.inter(
                                                                                  fontWeight: FontWeight.w500,
                                                                                  fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                ),
                                                                                color: Color(0xFFFBBF24),
                                                                                fontSize: 10.0,
                                                                                letterSpacing: 0.0,
                                                                                fontWeight: FontWeight.w500,
                                                                                fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                              ),
                                                                        ),
                                                                      ),
                                                                    ),
                                                                ],
                                                              ),
                                                            ],
                                                          ),
                                                        ),
                                                        StyledDivider(
                                                          thickness: 2.0,
                                                          color:
                                                              Color(0xFF27272A),
                                                          lineStyle:
                                                              DividerLineStyle
                                                                  .dotted,
                                                        ),
                                                        Padding(
                                                          padding:
                                                              EdgeInsetsDirectional
                                                                  .fromSTEB(
                                                                      0.0,
                                                                      12.0,
                                                                      0.0,
                                                                      0.0),
                                                          child: Column(
                                                            mainAxisSize:
                                                                MainAxisSize
                                                                    .max,
                                                            children: [
                                                              Align(
                                                                alignment:
                                                                    AlignmentDirectional(
                                                                        0.0,
                                                                        0.0),
                                                                child: Row(
                                                                  mainAxisSize:
                                                                      MainAxisSize
                                                                          .max,
                                                                  mainAxisAlignment:
                                                                      MainAxisAlignment
                                                                          .spaceBetween,
                                                                  children: [
                                                                    Row(
                                                                      mainAxisSize:
                                                                          MainAxisSize
                                                                              .max,
                                                                      mainAxisAlignment:
                                                                          MainAxisAlignment
                                                                              .start,
                                                                      children: [
                                                                        Padding(
                                                                          padding: EdgeInsetsDirectional.fromSTEB(
                                                                              0.0,
                                                                              0.0,
                                                                              8.0,
                                                                              0.0),
                                                                          child:
                                                                              Icon(
                                                                            Icons.directions_bus,
                                                                            color:
                                                                                Color(0xFF3B82F6),
                                                                            size:
                                                                                20.0,
                                                                          ),
                                                                        ),
                                                                        Padding(
                                                                          padding: EdgeInsetsDirectional.fromSTEB(
                                                                              6.0,
                                                                              0.0,
                                                                              0.0,
                                                                              0.0),
                                                                          child:
                                                                              Text(
                                                                            'VOLTA',
                                                                            style: FlutterFlowTheme.of(context).bodyMedium.override(
                                                                                  font: GoogleFonts.inter(
                                                                                    fontWeight: FontWeight.bold,
                                                                                    fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                  ),
                                                                                  color: Color(0xFF3B82F6),
                                                                                  fontSize: 16.0,
                                                                                  letterSpacing: 0.0,
                                                                                  fontWeight: FontWeight.bold,
                                                                                  fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                ),
                                                                          ),
                                                                        ),
                                                                      ],
                                                                    ),
                                                                  ],
                                                                ),
                                                              ),
                                                              Align(
                                                                alignment:
                                                                    AlignmentDirectional(
                                                                        -1.0,
                                                                        0.0),
                                                                child: Padding(
                                                                  padding: EdgeInsetsDirectional
                                                                      .fromSTEB(
                                                                          0.0,
                                                                          24.0,
                                                                          0.0,
                                                                          4.0),
                                                                  child: Text(
                                                                    'Aguardando confirma├º├úo.',
                                                                    style: FlutterFlowTheme.of(
                                                                            context)
                                                                        .bodyMedium
                                                                        .override(
                                                                          font:
                                                                              GoogleFonts.inter(
                                                                            fontWeight:
                                                                                FontWeight.w500,
                                                                            fontStyle:
                                                                                FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                          ),
                                                                          color:
                                                                              Color(0xFFA1A1AA),
                                                                          fontSize:
                                                                              14.0,
                                                                          letterSpacing:
                                                                              1.5,
                                                                          fontWeight:
                                                                              FontWeight.w500,
                                                                          fontStyle: FlutterFlowTheme.of(context)
                                                                              .bodyMedium
                                                                              .fontStyle,
                                                                        ),
                                                                  ),
                                                                ),
                                                              ),
                                                              Column(
                                                                mainAxisSize:
                                                                    MainAxisSize
                                                                        .max,
                                                                children: [
                                                                  Padding(
                                                                    padding: EdgeInsetsDirectional
                                                                        .fromSTEB(
                                                                            0.0,
                                                                            12.0,
                                                                            0.0,
                                                                            0.0),
                                                                    child: Row(
                                                                      mainAxisSize:
                                                                          MainAxisSize
                                                                              .max,
                                                                      mainAxisAlignment:
                                                                          MainAxisAlignment
                                                                              .spaceBetween,
                                                                      children: [
                                                                        Text(
                                                                          'Ocupa├º├úo do ├┤nibus:',
                                                                          style: FlutterFlowTheme.of(context)
                                                                              .bodyMedium
                                                                              .override(
                                                                                font: GoogleFonts.inter(
                                                                                  fontWeight: FlutterFlowTheme.of(context).bodyMedium.fontWeight,
                                                                                  fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                ),
                                                                                color: Color(0xFFA1A1AA),
                                                                                fontSize: 12.0,
                                                                                letterSpacing: 0.0,
                                                                                fontWeight: FlutterFlowTheme.of(context).bodyMedium.fontWeight,
                                                                                fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                              ),
                                                                        ),
                                                                        Text(
                                                                          '${valueOrDefault<String>(
                                                                            getJsonField(
                                                                              functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                              r'''$.ocupados_volta''',
                                                                            )?.toString(),
                                                                            '0',
                                                                          )}/${stackConfiguracaoOnibusRow.capacidadeTotal?.toString()}',
                                                                          style: FlutterFlowTheme.of(context)
                                                                              .bodyMedium
                                                                              .override(
                                                                                font: GoogleFonts.inter(
                                                                                  fontWeight: FontWeight.bold,
                                                                                  fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                ),
                                                                                color: Colors.white,
                                                                                fontSize: 12.0,
                                                                                letterSpacing: 0.0,
                                                                                fontWeight: FontWeight.bold,
                                                                                fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                              ),
                                                                        ),
                                                                      ],
                                                                    ),
                                                                  ),
                                                                  Padding(
                                                                    padding: EdgeInsetsDirectional
                                                                        .fromSTEB(
                                                                            0.0,
                                                                            10.0,
                                                                            0.0,
                                                                            0.0),
                                                                    child:
                                                                        LinearPercentIndicator(
                                                                      percent: valueOrDefault<
                                                                              double>(
                                                                            getJsonField(
                                                                              functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                              r'''$.ocupados_volta''',
                                                                            ),
                                                                            0.0,
                                                                          ) /
                                                                          valueOrDefault<
                                                                              double>(
                                                                            getJsonField(
                                                                              functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                              r'''$.capacidade''',
                                                                            ),
                                                                            0.0,
                                                                          ),
                                                                      lineHeight:
                                                                          8.0,
                                                                      animation:
                                                                          true,
                                                                      animateFromLastPercent:
                                                                          true,
                                                                      progressColor:
                                                                          Color(
                                                                              0xFFFBBF24),
                                                                      backgroundColor:
                                                                          Color(
                                                                              0xFF27272A),
                                                                      barRadius:
                                                                          Radius.circular(
                                                                              8.0),
                                                                      padding:
                                                                          EdgeInsets
                                                                              .zero,
                                                                    ),
                                                                  ),
                                                                  if (getJsonField(
                                                                        functions.calcularPainelAoVivo(
                                                                            telaPrincipalInscricoesAtuaisRowList.toList(),
                                                                            currentUserUid,
                                                                            stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                        r'''$.espera_volta''',
                                                                      ) >
                                                                      0)
                                                                    Align(
                                                                      alignment:
                                                                          AlignmentDirectional(
                                                                              1.0,
                                                                              0.0),
                                                                      child:
                                                                          Padding(
                                                                        padding: EdgeInsetsDirectional.fromSTEB(
                                                                            0.0,
                                                                            8.0,
                                                                            0.0,
                                                                            0.0),
                                                                        child:
                                                                            Text(
                                                                          '+ ${valueOrDefault<String>(
                                                                            getJsonField(
                                                                              functions.calcularPainelAoVivo(telaPrincipalInscricoesAtuaisRowList.toList(), currentUserUid, stackConfiguracaoOnibusRow.capacidadeTotal!),
                                                                              r'''$.espera_volta''',
                                                                            )?.toString(),
                                                                            '0',
                                                                          )} pessoas esperando',
                                                                          style: FlutterFlowTheme.of(context)
                                                                              .bodyMedium
                                                                              .override(
                                                                                font: GoogleFonts.inter(
                                                                                  fontWeight: FontWeight.w500,
                                                                                  fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                ),
                                                                                color: Color(0xFFFBBF24),
                                                                                fontSize: 10.0,
                                                                                letterSpacing: 0.0,
                                                                                fontWeight: FontWeight.w500,
                                                                                fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                              ),
                                                                        ),
                                                                      ),
                                                                    ),
                                                                ],
                                                              ),
                                                            ],
                                                          ),
                                                        ),
                                                      ],
                                                    ),
                                                  ),
                                                ),
                                              ),
                                              Padding(
                                                padding: EdgeInsetsDirectional
                                                    .fromSTEB(
                                                        0.0, 24.0, 0.0, 0.0),
                                                child: InkWell(
                                                  splashColor:
                                                      Colors.transparent,
                                                  focusColor:
                                                      Colors.transparent,
                                                  hoverColor:
                                                      Colors.transparent,
                                                  highlightColor:
                                                      Colors.transparent,
                                                  onTap: () async {
                                                    await showModalBottomSheet(
                                                      isScrollControlled: true,
                                                      backgroundColor:
                                                          Colors.transparent,
                                                      barrierColor:
                                                          Color(0x2809090B),
                                                      context: context,
                                                      builder: (context) {
                                                        return GestureDetector(
                                                          onTap: () {
                                                            FocusScope.of(
                                                                    context)
                                                                .unfocus();
                                                            FocusManager
                                                                .instance
                                                                .primaryFocus
                                                                ?.unfocus();
                                                          },
                                                          child: Padding(
                                                            padding: MediaQuery
                                                                .viewInsetsOf(
                                                                    context),
                                                            child:
                                                                FormularioInteresseWidget(),
                                                          ),
                                                        );
                                                      },
                                                    ).then((value) =>
                                                        safeSetState(() {}));
                                                  },
                                                  child: Container(
                                                    height: 56.0,
                                                    decoration: BoxDecoration(
                                                      color: Color(0xFF10B981),
                                                      borderRadius:
                                                          BorderRadius.circular(
                                                              16.0),
                                                      border: Border.all(
                                                        width: 1.0,
                                                      ),
                                                    ),
                                                    child: Padding(
                                                      padding:
                                                          EdgeInsetsDirectional
                                                              .fromSTEB(
                                                                  20.0,
                                                                  0.0,
                                                                  20.0,
                                                                  0.0),
                                                      child: Row(
                                                        mainAxisSize:
                                                            MainAxisSize.max,
                                                        mainAxisAlignment:
                                                            MainAxisAlignment
                                                                .spaceBetween,
                                                        children: [
                                                          Row(
                                                            mainAxisSize:
                                                                MainAxisSize
                                                                    .max,
                                                            mainAxisAlignment:
                                                                MainAxisAlignment
                                                                    .start,
                                                            children: [
                                                              Padding(
                                                                padding:
                                                                    EdgeInsetsDirectional
                                                                        .fromSTEB(
                                                                            0.0,
                                                                            0.0,
                                                                            12.0,
                                                                            0.0),
                                                                child: Icon(
                                                                  Icons
                                                                      .check_circle_outline_rounded,
                                                                  color: Color(
                                                                      0xFF09090B),
                                                                  size: 20.0,
                                                                ),
                                                              ),
                                                              Align(
                                                                alignment:
                                                                    AlignmentDirectional(
                                                                        0.0,
                                                                        0.0),
                                                                child: Text(
                                                                  'DECLARAR INTERESSE',
                                                                  style: FlutterFlowTheme.of(
                                                                          context)
                                                                      .bodyMedium
                                                                      .override(
                                                                        font: GoogleFonts
                                                                            .inter(
                                                                          fontWeight:
                                                                              FontWeight.bold,
                                                                          fontStyle: FlutterFlowTheme.of(context)
                                                                              .bodyMedium
                                                                              .fontStyle,
                                                                        ),
                                                                        color: Color(
                                                                            0xFF09090B),
                                                                        letterSpacing:
                                                                            0.0,
                                                                        fontWeight:
                                                                            FontWeight.bold,
                                                                        fontStyle: FlutterFlowTheme.of(context)
                                                                            .bodyMedium
                                                                            .fontStyle,
                                                                      ),
                                                                ),
                                                              ),
                                                            ],
                                                          ),
                                                          Icon(
                                                            Icons.chevron_right,
                                                            color: Color(
                                                                0xFF52525B),
                                                            size: 20.0,
                                                          ),
                                                        ],
                                                      ),
                                                    ),
                                                  ),
                                                ),
                                              ),
                                            ],
                                          );
                                        } else {
                                          return Column(
                                            mainAxisSize: MainAxisSize.max,
                                            children: [
                                              Padding(
                                                padding: EdgeInsetsDirectional
                                                    .fromSTEB(
                                                        0.0, 32.0, 0.0, 0.0),
                                                child: Container(
                                                  decoration: BoxDecoration(
                                                    color: Color(0xFF18181B),
                                                    borderRadius:
                                                        BorderRadius.circular(
                                                            24.0),
                                                    border: Border.all(
                                                      color: Color(0xFF27272A),
                                                      width: 1.0,
                                                    ),
                                                  ),
                                                  child: Padding(
                                                    padding:
                                                        EdgeInsetsDirectional
                                                            .fromSTEB(
                                                                20.0,
                                                                24.0,
                                                                20.0,
                                                                24.0),
                                                    child: Column(
                                                      mainAxisSize:
                                                          MainAxisSize.max,
                                                      crossAxisAlignment:
                                                          CrossAxisAlignment
                                                              .start,
                                                      children: [
                                                        Padding(
                                                          padding:
                                                              EdgeInsetsDirectional
                                                                  .fromSTEB(
                                                                      0.0,
                                                                      0.0,
                                                                      0.0,
                                                                      12.0),
                                                          child: Column(
                                                            mainAxisSize:
                                                                MainAxisSize
                                                                    .max,
                                                            children: [
                                                              Align(
                                                                alignment:
                                                                    AlignmentDirectional(
                                                                        0.0,
                                                                        0.0),
                                                                child: Row(
                                                                  mainAxisSize:
                                                                      MainAxisSize
                                                                          .max,
                                                                  mainAxisAlignment:
                                                                      MainAxisAlignment
                                                                          .spaceBetween,
                                                                  children: [
                                                                    Row(
                                                                      mainAxisSize:
                                                                          MainAxisSize
                                                                              .max,
                                                                      mainAxisAlignment:
                                                                          MainAxisAlignment
                                                                              .start,
                                                                      children: [
                                                                        Padding(
                                                                          padding: EdgeInsetsDirectional.fromSTEB(
                                                                              0.0,
                                                                              0.0,
                                                                              8.0,
                                                                              0.0),
                                                                          child:
                                                                              Icon(
                                                                            Icons.directions_bus,
                                                                            color:
                                                                                Color(0xFF10B981),
                                                                            size:
                                                                                20.0,
                                                                          ),
                                                                        ),
                                                                        Padding(
                                                                          padding: EdgeInsetsDirectional.fromSTEB(
                                                                              6.0,
                                                                              0.0,
                                                                              0.0,
                                                                              0.0),
                                                                          child:
                                                                              Text(
                                                                            'IDA',
                                                                            style: FlutterFlowTheme.of(context).bodyMedium.override(
                                                                                  font: GoogleFonts.inter(
                                                                                    fontWeight: FontWeight.bold,
                                                                                    fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                  ),
                                                                                  color: Color(0xFF10B981),
                                                                                  fontSize: 16.0,
                                                                                  letterSpacing: 0.0,
                                                                                  fontWeight: FontWeight.bold,
                                                                                  fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                ),
                                                                          ),
                                                                        ),
                                                                      ],
                                                                    ),
                                                                    Align(
                                                                      alignment:
                                                                          AlignmentDirectional(
                                                                              1.0,
                                                                              0.0),
                                                                      child:
                                                                          Container(
                                                                        height:
                                                                            28.0,
                                                                        decoration:
                                                                            BoxDecoration(
                                                                          color:
                                                                              Color(0xFF27272A),
                                                                          borderRadius:
                                                                              BorderRadius.circular(20.0),
                                                                          shape:
                                                                              BoxShape.rectangle,
                                                                          border:
                                                                              Border.all(
                                                                            color:
                                                                                Color(0xFF52525B),
                                                                            width:
                                                                                1.0,
                                                                          ),
                                                                        ),
                                                                        child:
                                                                            Row(
                                                                          mainAxisSize:
                                                                              MainAxisSize.max,
                                                                          children: [
                                                                            Align(
                                                                              alignment: AlignmentDirectional(0.0, 0.0),
                                                                              child: Padding(
                                                                                padding: EdgeInsetsDirectional.fromSTEB(6.0, 0.0, 4.0, 0.0),
                                                                                child: Icon(
                                                                                  Icons.lock_rounded,
                                                                                  color: Color(0xFF52525B),
                                                                                  size: 14.0,
                                                                                ),
                                                                              ),
                                                                            ),
                                                                            Align(
                                                                              alignment: AlignmentDirectional(0.0, 0.0),
                                                                              child: Padding(
                                                                                padding: EdgeInsetsDirectional.fromSTEB(0.0, 0.0, 12.0, 0.0),
                                                                                child: Text(
                                                                                  'FECHADO',
                                                                                  textAlign: TextAlign.center,
                                                                                  style: FlutterFlowTheme.of(context).bodyMedium.override(
                                                                                        font: GoogleFonts.inter(
                                                                                          fontWeight: FontWeight.bold,
                                                                                          fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                        ),
                                                                                        color: Color(0xFF818187),
                                                                                        fontSize: 10.0,
                                                                                        letterSpacing: 0.0,
                                                                                        fontWeight: FontWeight.bold,
                                                                                        fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                      ),
                                                                                ),
                                                                              ),
                                                                            ),
                                                                          ],
                                                                        ),
                                                                      ),
                                                                    ),
                                                                  ],
                                                                ),
                                                              ),
                                                              Align(
                                                                alignment:
                                                                    AlignmentDirectional(
                                                                        -1.0,
                                                                        0.0),
                                                                child: Padding(
                                                                  padding: EdgeInsetsDirectional
                                                                      .fromSTEB(
                                                                          0.0,
                                                                          24.0,
                                                                          0.0,
                                                                          4.0),
                                                                  child: Text(
                                                                    'Formul├írio fechado. Aguarde.',
                                                                    style: FlutterFlowTheme.of(
                                                                            context)
                                                                        .bodyMedium
                                                                        .override(
                                                                          font:
                                                                              GoogleFonts.inter(
                                                                            fontWeight:
                                                                                FontWeight.w500,
                                                                            fontStyle:
                                                                                FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                          ),
                                                                          color:
                                                                              Color(0xFFA1A1AA),
                                                                          fontSize:
                                                                              10.0,
                                                                          letterSpacing:
                                                                              1.5,
                                                                          fontWeight:
                                                                              FontWeight.w500,
                                                                          fontStyle: FlutterFlowTheme.of(context)
                                                                              .bodyMedium
                                                                              .fontStyle,
                                                                        ),
                                                                  ),
                                                                ),
                                                              ),
                                                            ],
                                                          ),
                                                        ),
                                                        StyledDivider(
                                                          thickness: 2.0,
                                                          color:
                                                              Color(0xFF27272A),
                                                          lineStyle:
                                                              DividerLineStyle
                                                                  .dotted,
                                                        ),
                                                        Padding(
                                                          padding:
                                                              EdgeInsetsDirectional
                                                                  .fromSTEB(
                                                                      0.0,
                                                                      12.0,
                                                                      0.0,
                                                                      0.0),
                                                          child: Column(
                                                            mainAxisSize:
                                                                MainAxisSize
                                                                    .max,
                                                            children: [
                                                              Align(
                                                                alignment:
                                                                    AlignmentDirectional(
                                                                        0.0,
                                                                        0.0),
                                                                child: Row(
                                                                  mainAxisSize:
                                                                      MainAxisSize
                                                                          .max,
                                                                  mainAxisAlignment:
                                                                      MainAxisAlignment
                                                                          .spaceBetween,
                                                                  children: [
                                                                    Row(
                                                                      mainAxisSize:
                                                                          MainAxisSize
                                                                              .max,
                                                                      mainAxisAlignment:
                                                                          MainAxisAlignment
                                                                              .start,
                                                                      children: [
                                                                        Padding(
                                                                          padding: EdgeInsetsDirectional.fromSTEB(
                                                                              0.0,
                                                                              0.0,
                                                                              8.0,
                                                                              0.0),
                                                                          child:
                                                                              Icon(
                                                                            Icons.directions_bus,
                                                                            color:
                                                                                Color(0xFF3B82F6),
                                                                            size:
                                                                                20.0,
                                                                          ),
                                                                        ),
                                                                        Padding(
                                                                          padding: EdgeInsetsDirectional.fromSTEB(
                                                                              6.0,
                                                                              0.0,
                                                                              0.0,
                                                                              0.0),
                                                                          child:
                                                                              Text(
                                                                            'VOLTA',
                                                                            style: FlutterFlowTheme.of(context).bodyMedium.override(
                                                                                  font: GoogleFonts.inter(
                                                                                    fontWeight: FontWeight.bold,
                                                                                    fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                  ),
                                                                                  color: Color(0xFF3B82F6),
                                                                                  fontSize: 16.0,
                                                                                  letterSpacing: 0.0,
                                                                                  fontWeight: FontWeight.bold,
                                                                                  fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                ),
                                                                          ),
                                                                        ),
                                                                      ],
                                                                    ),
                                                                    Align(
                                                                      alignment:
                                                                          AlignmentDirectional(
                                                                              1.0,
                                                                              0.0),
                                                                      child:
                                                                          Container(
                                                                        height:
                                                                            28.0,
                                                                        decoration:
                                                                            BoxDecoration(
                                                                          color:
                                                                              Color(0xFF27272A),
                                                                          borderRadius:
                                                                              BorderRadius.circular(20.0),
                                                                          shape:
                                                                              BoxShape.rectangle,
                                                                          border:
                                                                              Border.all(
                                                                            color:
                                                                                Color(0xFF52525B),
                                                                            width:
                                                                                1.0,
                                                                          ),
                                                                        ),
                                                                        child:
                                                                            Row(
                                                                          mainAxisSize:
                                                                              MainAxisSize.max,
                                                                          children: [
                                                                            Align(
                                                                              alignment: AlignmentDirectional(0.0, 0.0),
                                                                              child: Padding(
                                                                                padding: EdgeInsetsDirectional.fromSTEB(6.0, 0.0, 4.0, 0.0),
                                                                                child: Icon(
                                                                                  Icons.lock_rounded,
                                                                                  color: Color(0xFF818187),
                                                                                  size: 14.0,
                                                                                ),
                                                                              ),
                                                                            ),
                                                                            Align(
                                                                              alignment: AlignmentDirectional(0.0, 0.0),
                                                                              child: Padding(
                                                                                padding: EdgeInsetsDirectional.fromSTEB(0.0, 0.0, 12.0, 0.0),
                                                                                child: Text(
                                                                                  'FECHADO',
                                                                                  textAlign: TextAlign.center,
                                                                                  style: FlutterFlowTheme.of(context).bodyMedium.override(
                                                                                        font: GoogleFonts.inter(
                                                                                          fontWeight: FontWeight.bold,
                                                                                          fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                        ),
                                                                                        color: Color(0xFF818187),
                                                                                        fontSize: 10.0,
                                                                                        letterSpacing: 0.0,
                                                                                        fontWeight: FontWeight.bold,
                                                                                        fontStyle: FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                                      ),
                                                                                ),
                                                                              ),
                                                                            ),
                                                                          ],
                                                                        ),
                                                                      ),
                                                                    ),
                                                                  ],
                                                                ),
                                                              ),
                                                              Align(
                                                                alignment:
                                                                    AlignmentDirectional(
                                                                        -1.0,
                                                                        0.0),
                                                                child: Padding(
                                                                  padding: EdgeInsetsDirectional
                                                                      .fromSTEB(
                                                                          0.0,
                                                                          24.0,
                                                                          0.0,
                                                                          4.0),
                                                                  child: Text(
                                                                    'Formul├írio fechado. Aguarde.',
                                                                    style: FlutterFlowTheme.of(
                                                                            context)
                                                                        .bodyMedium
                                                                        .override(
                                                                          font:
                                                                              GoogleFonts.inter(
                                                                            fontWeight:
                                                                                FontWeight.w500,
                                                                            fontStyle:
                                                                                FlutterFlowTheme.of(context).bodyMedium.fontStyle,
                                                                          ),
                                                                          color:
                                                                              Color(0xFFA1A1AA),
                                                                          fontSize:
                                                                              10.0,
                                                                          letterSpacing:
                                                                              1.5,
                                                                          fontWeight:
                                                                              FontWeight.w500,
                                                                          fontStyle: FlutterFlowTheme.of(context)
                                                                              .bodyMedium
                                                                              .fontStyle,
                                                                        ),
                                                                  ),
                                                                ),
                                                              ),
                                                            ],
                                                          ),
                                                        ),
                                                      ],
                                                    ),
                                                  ),
                                                ),
                                              ),
                                              Padding(
                                                padding: EdgeInsetsDirectional
                                                    .fromSTEB(
                                                        0.0, 24.0, 0.0, 0.0),
                                                child: Container(
                                                  height: 56.0,
                                                  decoration: BoxDecoration(
                                                    color: Color(0xFF27272A),
                                                    borderRadius:
                                                        BorderRadius.circular(
                                                            16.0),
                                                    border: Border.all(
                                                      width: 1.0,
                                                    ),
                                                  ),
                                                  child: Padding(
                                                    padding:
                                                        EdgeInsetsDirectional
                                                            .fromSTEB(20.0, 0.0,
                                                                20.0, 0.0),
                                                    child: Row(
                                                      mainAxisSize:
                                                          MainAxisSize.max,
                                                      mainAxisAlignment:
                                                          MainAxisAlignment
                                                              .center,
                                                      children: [
                                                        Row(
                                                          mainAxisSize:
                                                              MainAxisSize.max,
                                                          mainAxisAlignment:
                                                              MainAxisAlignment
                                                                  .start,
                                                          children: [
                                                            Padding(
                                                              padding:
                                                                  EdgeInsetsDirectional
                                                                      .fromSTEB(
                                                                          0.0,
                                                                          0.0,
                                                                          12.0,
                                                                          0.0),
                                                              child: Icon(
                                                                Icons
                                                                    .calendar_today_outlined,
                                                                color: Color(
                                                                    0xFF71717A),
                                                                size: 20.0,
                                                              ),
                                                            ),
                                                            Align(
                                                              alignment:
                                                                  AlignmentDirectional(
                                                                      0.0, 0.0),
                                                              child: Text(
                                                                'FORMUL├üRIO FECHADO.',
                                                                style: FlutterFlowTheme.of(
                                                                        context)
                                                                    .bodyMedium
                                                                    .override(
                                                                      font: GoogleFonts
                                                                          .inter(
                                                                        fontWeight:
                                                                            FontWeight.bold,
                                                                        fontStyle: FlutterFlowTheme.of(context)
                                                                            .bodyMedium
                                                                            .fontStyle,
                                                                      ),
                                                                      color: Color(
                                                                          0xFF71717A),
                                                                      letterSpacing:
                                                                          0.0,
                                                                      fontWeight:
                                                                          FontWeight
                                                                              .bold,
                                                                      fontStyle: FlutterFlowTheme.of(
                                                                              context)
                                                                          .bodyMedium
                                                                          .fontStyle,
                                                                    ),
                                                              ),
                                                            ),
                                                          ],
                                                        ),
                                                      ],
                                                    ),
                                                  ),
                                                ),
                                              ),
                                            ],
                                          );
                                        }
                                      },
                                    );
                                  },
                                ),
                              ),
                            ],
                          );
                        },
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        );
      },
    );
  }
}
