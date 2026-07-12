import 'dart:convert';
import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:intl/intl.dart';
import 'package:timeago/timeago.dart' as timeago;
import 'lat_lng.dart';
import 'place.dart';
import 'uploaded_file.dart';
import '/backend/supabase/supabase.dart';
import '/auth/supabase_auth/auth_util.dart';

bool isJanelaAberta(
  DateTime currentTime,
  int dbDiaAbertura,
  String dbHoraAbertura,
  int dbDiaFechamento,
  String dbHoraFechamento,
) {
// 1. Converte o dia do FlutterFlow (1=Seg, 7=Dom) para o padrão do nosso Supabase (0=Dom, 4=Qui)
// 1. Converte o dia do FlutterFlow (1=Seg, 7=Dom) para o padrão do nosso Supabase (0=Dom, 4=Qui)
  int currentDay = currentTime.weekday;
  if (currentDay == 7) currentDay = 0;

  // 2. Função auxiliar blindada contra formatos de data do FlutterFlow
  int parseTimeToMinutes(String timeStr) {
    // Se o FlutterFlow mandar a data junto (ex: "2026-04-16 12:00:00"), pegamos só a última parte.
    if (timeStr.contains(' ')) {
      timeStr = timeStr.split(' ').last;
    }

    // Agora dividimos a hora dos minutos em segurança
    List<String> parts = timeStr.split(':');
    return (int.parse(parts[0]) * 60) + int.parse(parts[1]);
  }

  int currentMinutes = (currentTime.hour * 60) + currentTime.minute;
  int startMinutes = parseTimeToMinutes(dbHoraAbertura);
  int endMinutes = parseTimeToMinutes(dbHoraFechamento);

  // 3. A Lógica de Validação
  // Se abre e fecha no mesmo dia
  if (dbDiaAbertura == dbDiaFechamento) {
    if (currentDay == dbDiaAbertura) {
      return currentMinutes >= startMinutes && currentMinutes <= endMinutes;
    }
  }
  // Se fecha em um dia diferente (ex: Qui a Sex)
  else {
    // Está no dia exato de abertura, mas já passou da hora?
    if (currentDay == dbDiaAbertura && currentMinutes >= startMinutes) {
      return true;
    }
    // Está no dia exato de fechamento, mas ainda é cedo?
    else if (currentDay == dbDiaFechamento && currentMinutes <= endMinutes) {
      return true;
    }
    // Está em um dia inteiro no meio do caminho (ex: abre quarta, fecha sexta, hoje é quinta)
    else if (currentDay > dbDiaAbertura && currentDay < dbDiaFechamento) {
      return true;
    }
  }

  // Se não caiu em nenhuma regra acima, está fechado.
  return false;
}

dynamic calcularPainelAoVivo(
  List<InscricoesAtuaisRow> inscricoes,
  String meuPerfilId,
  int capacidade,
) {
// Garantia de segurança caso a lista venha vazia do Supabase
  final lista = inscricoes ?? [];

  int ocupadosIda = 0;
  int esperaIda = 0;
  int ocupadosVolta = 0;
  int esperaVolta = 0;

  DateTime? minhaOrdem;
  String meuStatusIda = 'nenhum';
  String meuStatusVolta = 'nenhum';

  // 1. Conta todos os alunos e descobre quem sou eu na fila
  for (var row in lista) {
    if (row.statusVagaIda == 'confirmado') ocupadosIda++;
    if (row.statusVagaIda == 'lista_espera') esperaIda++;

    if (row.statusVagaVolta == 'confirmado') ocupadosVolta++;
    if (row.statusVagaVolta == 'lista_espera') esperaVolta++;

    if (row.perfilId == meuPerfilId) {
      minhaOrdem = row.ordemChegada;
      meuStatusIda = row.statusVagaIda ?? 'nenhum';
      meuStatusVolta = row.statusVagaVolta ?? 'nenhum';
    }
  }

  // 2. Calcula as posições exatas
  int posGeralIda = 0;
  int posIda = 0; // Posição dentro do meu grupo atual (Confirmado ou Espera)

  int posGeralVolta = 0;
  int posVolta = 0; // Posição dentro do meu grupo atual na volta

  // --- CÁLCULOS DA IDA ---
  if (minhaOrdem != null &&
      meuStatusIda != 'nenhum' &&
      meuStatusIda != 'cancelado') {
    posGeralIda = 1;
    posIda = 1;

    for (var row in lista) {
      if (row.ordemChegada != null && row.ordemChegada!.isBefore(minhaOrdem!)) {
        // Conta para a Posição Geral (qualquer um que chegou antes e está ativo)
        if (row.statusVagaIda != 'cancelado' && row.statusVagaIda != 'nenhum') {
          posGeralIda++;
        }
        // Conta para a Posição no Grupo (apenas quem tem o MESMO status que eu e chegou antes)
        if (row.statusVagaIda == meuStatusIda) {
          posIda++;
        }
      }
    }
  }

  // --- CÁLCULOS DA VOLTA ---
  if (minhaOrdem != null &&
      meuStatusVolta != 'nenhum' &&
      meuStatusVolta != 'cancelado') {
    posGeralVolta = 1;
    posVolta = 1;

    for (var row in lista) {
      if (row.ordemChegada != null && row.ordemChegada!.isBefore(minhaOrdem!)) {
        // Conta para a Posição Geral Volta
        if (row.statusVagaVolta != 'cancelado' &&
            row.statusVagaVolta != 'nenhum') {
          posGeralVolta++;
        }
        // Conta para a Posição no Grupo Volta
        if (row.statusVagaVolta == meuStatusVolta) {
          posVolta++;
        }
      }
    }
  }

  // 3. Devolve o pacote JSON pronto
  return {
    "capacidade": capacidade,
    // Retornos da Ida
    "ocupados_ida": ocupadosIda,
    "espera_ida": esperaIda,
    "posicao_geral_ida": posGeralIda, // Novo: Posição na lista inteira
    "posicao_ida": posIda, // Antigo: Posição relativa ao grupo
    "status_ida": meuStatusIda,
    // Retornos da Volta
    "ocupados_volta": ocupadosVolta,
    "espera_volta": esperaVolta,
    "posicao_geral_volta": posGeralVolta, // Novo: Posição na lista inteira
    "posicao_volta": posVolta, // Antigo: Posição relativa ao grupo
    "status_volta": meuStatusVolta
  };
}

String ocultarCPF(String? cpfBruto) {
// 1. Se o campo vier nulo ou vazio do banco, não exibe nada
  if (cpfBruto == null || cpfBruto.isEmpty) {
    return '';
  }

  // 2. Remove pontos e traços caso o CPF já venha formatado do banco
  String apenasNumeros = cpfBruto.replaceAll(RegExp(r'[^0-9]'), '');

  // 3. Verifica se tem 11 dígitos. Se for um dado inválido, exibe como veio
  if (apenasNumeros.length != 11) {
    return cpfBruto;
  }

  // 4. Pega os números do meio e monta a estrutura mascarada
  String parte1 = apenasNumeros.substring(3, 6);
  String parte2 = apenasNumeros.substring(6, 9);

  return '***.$parte1.$parte2-**';
}
