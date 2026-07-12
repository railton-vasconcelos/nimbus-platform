// Automatic FlutterFlow imports
import '/backend/supabase/supabase.dart';
import '/flutter_flow/flutter_flow_theme.dart';
import '/flutter_flow/flutter_flow_util.dart';
import 'index.dart'; // Imports other custom actions
import '/flutter_flow/custom_functions.dart'; // Imports custom functions
import 'package:flutter/material.dart';
// Begin custom action code
// DO NOT REMOVE OR MODIFY THE CODE ABOVE!

import 'dart:async';

Timer? _windowTimer;
Duration _timeOffset =
    Duration.zero; // Guarda a diferença entre o celular e o servidor
bool _offsetCalculado = false; // Evita calcular a diferença mais de uma vez

Future agendarVerificacaoJanela() async {
  _windowTimer?.cancel();

  // SISTEMA ANTI-FRAUDE: Pega a hora real do Supabase apenas na primeira vez
  if (!_offsetCalculado) {
    try {
      // No FlutterFlow, usamos SupaFlow.client nativamente
      final resposta = await SupaFlow.client.rpc('obter_hora_servidor');
      final DateTime horaServidor =
          DateTime.parse(resposta.toString()).toLocal();

      // Calcula quanto o celular do aluno está mentindo (adiantado ou atrasado)
      _timeOffset = horaServidor.difference(DateTime.now());
      _offsetCalculado = true;
    } catch (e) {
      print('Erro ao buscar hora do servidor: $e');
      // Se der erro de internet, assume o horário do celular temporariamente
    }
  }

  // Lê as variáveis do App State convertendo tudo para texto primeiro de forma segura
  final int diaAbertura =
      int.tryParse(FFAppState().diaAbertura?.toString() ?? '0') ?? 0;
  final int diaFechamento =
      int.tryParse(FFAppState().diaFechamento?.toString() ?? '0') ?? 0;
  final String horaAbertura = FFAppState().horaAbertura?.toString() ?? '';
  final String horaFechamento = FFAppState().horaFechamento?.toString() ?? '';

  if (diaAbertura == 0 ||
      diaFechamento == 0 ||
      horaAbertura.isEmpty ||
      horaFechamento.isEmpty) {
    return;
  }

  final bool estaAberto = _verificarJanela(
      diaAbertura, diaFechamento, horaAbertura, horaFechamento);

  FFAppState().update(() {
    FFAppState().isAberto = estaAberto;
  });

  final Duration? proximaMudanca = _calcularProximaMudanca(
      diaAbertura, diaFechamento, horaAbertura, horaFechamento, estaAberto);

  if (proximaMudanca != null) {
    _windowTimer = Timer(proximaMudanca, () {
      agendarVerificacaoJanela();
    });
  }
}

// ─── Funções auxiliares (Agora protegidas contra alteração de relógio) ───────────

/// Retorna a hora do celular corrigida com base no servidor oficial
DateTime _getHoraReal() {
  return DateTime.now().add(_timeOffset);
}

bool _verificarJanela(
    int diaAbre, int diaFecha, String horaAbre, String horaFecha) {
  final DateTime agora = _getHoraReal(); // Usa a hora à prova de fraudes
  final int diaAtual = agora.weekday;

  int minAtual = (diaAtual - 1) * 24 * 60 + agora.hour * 60 + agora.minute;
  int minAbre = (diaAbre - 1) * 24 * 60 + _parseMinutos(horaAbre);
  int minFecha = (diaFecha - 1) * 24 * 60 + _parseMinutos(horaFecha);

  if (minAbre < minFecha) {
    return minAtual >= minAbre && minAtual < minFecha;
  } else {
    return minAtual >= minAbre || minAtual < minFecha;
  }
}

Duration? _calcularProximaMudanca(int diaAbre, int diaFecha, String horaAbre,
    String horaFecha, bool estaAberto) {
  final DateTime agora = _getHoraReal(); // Usa a hora à prova de fraudes
  final int diaAtual = agora.weekday;

  int minAtual = (diaAtual - 1) * 24 * 60 + agora.hour * 60 + agora.minute;
  int secAtual = agora.second;
  int minAbre = (diaAbre - 1) * 24 * 60 + _parseMinutos(horaAbre);
  int minFecha = (diaFecha - 1) * 24 * 60 + _parseMinutos(horaFecha);

  int minutosAteMudanca = 0;
  final int totalMinutosSemana = 7 * 24 * 60;

  if (estaAberto) {
    if (minAtual < minFecha) {
      minutosAteMudanca = minFecha - minAtual;
    } else {
      minutosAteMudanca = totalMinutosSemana - minAtual + minFecha;
    }
  } else {
    if (minAtual < minAbre) {
      minutosAteMudanca = minAbre - minAtual;
    } else {
      minutosAteMudanca = totalMinutosSemana - minAtual + minAbre;
    }
  }

  int totalSegundos = (minutosAteMudanca * 60) - secAtual;

  if (totalSegundos <= 0) {
    totalSegundos = 1;
  }

  return Duration(seconds: totalSegundos);
}

int _parseMinutos(String horaRaw) {
  try {
    String limpo = horaRaw.trim();
    if (limpo.contains('-')) {
      DateTime dt = DateTime.parse(limpo);
      return dt.hour * 60 + dt.minute;
    } else {
      final partes = limpo.split(':');
      return int.parse(partes[0]) * 60 + int.parse(partes[1]);
    }
  } catch (e) {
    return 0;
  }
}
