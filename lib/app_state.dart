import 'package:flutter/material.dart';

class FFAppState extends ChangeNotifier {
  static FFAppState _instance = FFAppState._internal();

  factory FFAppState() {
    return _instance;
  }

  FFAppState._internal();

  static void reset() {
    _instance = FFAppState._internal();
  }

  Future initializePersistedState() async {}

  void update(VoidCallback callback) {
    callback();
    notifyListeners();
  }

  bool _isAberto = false;
  bool get isAberto => _isAberto;
  set isAberto(bool value) {
    _isAberto = value;
  }

  String _horaAbertura = '';
  String get horaAbertura => _horaAbertura;
  set horaAbertura(String value) {
    _horaAbertura = value;
  }

  String _horaFechamento = '';
  String get horaFechamento => _horaFechamento;
  set horaFechamento(String value) {
    _horaFechamento = value;
  }

  int _diaAbertura = 0;
  int get diaAbertura => _diaAbertura;
  set diaAbertura(int value) {
    _diaAbertura = value;
  }

  int _diaFechamento = 0;
  int get diaFechamento => _diaFechamento;
  set diaFechamento(int value) {
    _diaFechamento = value;
  }
}
