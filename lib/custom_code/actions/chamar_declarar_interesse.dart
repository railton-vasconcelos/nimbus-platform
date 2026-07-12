// Automatic FlutterFlow imports
import '/backend/supabase/supabase.dart';
import '/flutter_flow/flutter_flow_theme.dart';
import '/flutter_flow/flutter_flow_util.dart';
import 'index.dart'; // Imports other custom actions
import '/flutter_flow/custom_functions.dart'; // Imports custom functions
import 'package:flutter/material.dart';
// Begin custom action code
// DO NOT REMOVE OR MODIFY THE CODE ABOVE!

Future<dynamic> chamarDeclararInteresse(
  String perfilId,
  String? pontoIda,
  String? pontoVolta,
) async {
  try {
    // 1. O FILTRO: Transforma o texto de cancelamento em um verdadeiro NULL
    // Adicionei também o "Cancelado." por segurança, caso a variável venha de outro botão.
    final String? pontoIdaTratado =
        (pontoIda == 'nao_utilizarei' || pontoIda == 'Cancelado.')
            ? null
            : pontoIda;
    final String? pontoVoltaTratado =
        (pontoVolta == 'nao_utilizarei' || pontoVolta == 'Cancelado.')
            ? null
            : pontoVolta;

    // 2. A CHAMADA: Faz a chamada direta à RPC no Supabase nativamente
    // Repare que agora estamos enviando as variáveis "Tratadas"
    final resposta = await SupaFlow.client.rpc(
      'declarar_interesse',
      params: {
        'p_perfil_id': perfilId,
        'p_ponto_ida': pontoIdaTratado,
        'p_ponto_volta': pontoVoltaTratado,
      },
    );

    // Retorna o JSON com os status (confirmado ou lista_espera)
    return resposta;
  } catch (e) {
    print('Erro ao chamar declarar_interesse: $e');
    return {"erro": e.toString()};
  }
}
