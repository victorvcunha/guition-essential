#!/usr/bin/env python3
"""Atalho para o gerador, que fica dentro da integração (custom_components/guition_essential/gerar_painel.py).

Uso no repositório: python3 gerar_painel.py [--config config/outro.json] [--saida outro.yaml]
"""
import os
import runpy

runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "custom_components", "guition_essential",
                            "gerar_painel.py"), run_name="__main__")
