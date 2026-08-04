# FlashTudy

FlashTudy é um app de cartas de estudo leve para desktop. Ele foi desenvolvido para permitir que você crie, revise e armazene suas perguntas e respostas localmente usando um backend Python e um frontend React/Vite.

## O que é o FlashTudy

Este app é uma versão MVP de um estudo de flashcards:

- escreva perguntas e respostas
- revise as cartas em uma sessão rápida
- marque cartas como acertadas ou para revisar
- armazene os dados localmente em SQLite
- rode o backend em Python e o frontend em React

## O que está neste repositório

- `backend/`
  - `flask_app.py` — backend local em Flask que expõe API HTTP para o frontend
  - `migrate_json_to_sqlite.py` — script para migrar os dados antigos em JSON para SQLite
  - `schema.sql` — esquema das tabelas `questions` e `progress`
- `data/`
  - `flashstudy.db` — banco SQLite usado pelo app
  - arquivos JSON antigos usados para migração
- `src/` — frontend React/Vite do app
- `src-tauri/` — configuração Tauri e código Rust para empacotamento

## Funcionalidades

- criar novas cartas de estudo
- editar e excluir cartas existentes
- buscar cartas por texto
- iniciar uma sessão de estudo com cartas embaralhadas
- virar a carta para ver a resposta
- marcar como `Acertou` ou `Revisar`
- progresso salvo em banco local

## Tecnologias usadas

- React + Vite no frontend
- Python + Flask no backend
- SQLite para armazenamento local
- Tauri para empacotamento desktop

## Como rodar localmente

1. Instale as dependências do Node:

```bash
npm install
```

2. Inicie o backend Python:

```bash
npm run start:backend
```

ou

```bash
python backend/flask_app.py
```

3. Inicie o frontend:

```bash
npm run dev
```

4. Abra em:

```text
http://localhost:1420
```

O backend estará atendendo em `http://127.0.0.1:8000`.

## Como o app funciona

- O frontend consulta as APIs REST do Flask para carregar cartas e progresso.
- Todas as cartas são armazenadas em SQLite em `data/flashstudy.db`.
- A experiência atual é focada em criação de cartas e revisão rápida em uma interface única.

## Empacotamento com Tauri

O repositório já inclui a estrutura inicial para empacotar com Tauri em `src-tauri/`.
A ideia de empacotamento atual é:

1. Buildar o frontend com Vite.
2. Converter o backend Python em um executável com PyInstaller.
3. Incluir o executável e o banco SQLite como recursos do Tauri.
4. Rodar `tauri build` para gerar o bundle nativo.

### Exemplo rápido de build do backend Python (Windows)

```bash
pip install pyinstaller
pyinstaller --onefile --add-data "data\flashstudy.db;data" --name flashstudy_backend backend/flask_app.py
```

Em seguida, copie o executável para `backend/` ou ajuste `src-tauri/tauri.conf.json` para apontar para o caminho correto.

## Observações

- Para desenvolvimento, a localização de dados em `data/` está OK.
- Para uma versão final, é melhor usar um diretório de dados do aplicativo (`app data`) e copiar o banco na primeira execução.
- O backend Python é ideal para este MVP, sem necessidade de migrar tudo para Rust agora.
