# Projeto Ambulância - Roteamento Inteligente
Projeto acadêmico de previsão de trânsito e decisão de rota para ambulâncias.  

O objetivo é criar um sistema que use dados de trânsito para sugerir a **melhor rota até o hospital**, considerando congestionamento, hora, dia da semana, fluxo de veículos e condições climáticas.

## Funcionalidades

- Treinamento de um modelo **RandomForest** para prever congestionamento.
- Ajuste dinâmico de pesos em um grafo de ruas baseado nas previsões do modelo.
- Encontrar a rota mais rápida ou com menor congestionamento usando **NetworkX**.
- Visualização da rota no grafo com destaque da melhor rota.

## Tecnologias e bibliotecas

- Python 3.13  
- Pandas  
- NumPy  
- Scikit-learn  
- NetworkX  
- Matplotlib  
- Joblib  

## Como usar

1. Coloque o CSV `transito_sorocaba.csv` na mesma pasta do script (colunas esperadas: `hora, dia_semana, rua_origem, rua_destino, fluxo, clima, congestionado, destino_hospital`).
2. Execute o script:

```bash
python Main.py

