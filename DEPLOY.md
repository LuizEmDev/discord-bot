# 🚀 Guia de Deploy do Bot de Apostas

## 📁 Estrutura Completa do Projeto

```
bot-apostas-discord/
│
├── 📄 bot.py                    # Arquivo principal
├── 📄 database.py               # Gerenciador de banco de dados
├── 📄 config_manager.py         # Gerenciador de configurações
├── 📄 queue_manager.py          # Gerenciador de filas
├── 📄 bet_manager.py            # Gerenciador de apostas
├── 📄 profile_manager.py        # Gerenciador de perfis
├── 📄 shop_manager.py           # Gerenciador de loja
├── 📄 punishment_manager.py     # Gerenciador de punições
├── 📄 logger_manager.py         # Gerenciador de logs
│
├── 📁 cogs/                     # Pasta de comandos
│   ├── 📄 __init__.py          # (vazio, necessário para Python)
│   ├── 📄 config_cog.py        # Comandos de configuração
│   ├── 📄 queue_cog.py         # Comandos de fila
│   ├── 📄 bet_cog.py           # Comandos de apostas
│   ├── 📄 profile_cog.py       # Comandos de perfil
│   ├── 📄 shop_cog.py          # Comandos de loja
│   ├── 📄 punishment_cog.py    # Comandos de punições
│   └── 📄 admin_cog.py         # Comandos administrativos
│
├── 📄 .env                      # Variáveis de ambiente (não commitar!)
├── 📄 .gitignore               # Arquivos ignorados pelo git
├── 📄 requirements.txt          # Dependências Python
├── 📄 README.md                 # Documentação principal
└── 📄 DEPLOY.md                 # Este arquivo

📦 Gerado automaticamente:
└── 📄 betting_bot.db           # Banco de dados SQLite
```

## 🔧 Setup Passo a Passo

### 1️⃣ Criar Aplicação no Discord

1. Acesse: https://discord.com/developers/applications
2. Clique em "New Application"
3. Dê um nome ao bot
4. Vá em "Bot" → "Add Bot"
5. **Importante:** Ative as seguintes Privileged Gateway Intents:
   - ✅ Server Members Intent
   - ✅ Message Content Intent
6. Copie o Token (guarde com segurança!)
7. Copie o Application ID (em "General Information")

### 2️⃣ Convidar o Bot

Use esta URL (substitua APPLICATION_ID):
```
https://discord.com/api/oauth2/authorize?client_id=APPLICATION_ID&permissions=8&scope=bot%20applications.commands
```

**Permissões Necessárias:**
- Manage Channels (criar canais)
- Manage Roles (adicionar cargos)
- Send Messages
- Embed Links
- Attach Files
- Read Message History
- Add Reactions
- Use Slash Commands

### 3️⃣ Instalar Python

**Windows:**
1. Baixe: https://www.python.org/downloads/
2. Instale marcando "Add Python to PATH"
3. Verifique: `python --version`

**Linux/Mac:**
```bash
# Linux (Ubuntu/Debian)
sudo apt update
sudo apt install python3 python3-pip

# Mac
brew install python3
```

### 4️⃣ Configurar Projeto

```bash
# Crie a pasta do projeto
mkdir bot-apostas-discord
cd bot-apostas-discord

# Crie a estrutura de pastas
mkdir cogs

# Copie todos os arquivos .py para as pastas corretas
```

### 5️⃣ Instalar Dependências

```bash
# Instale as bibliotecas necessárias
pip install -r requirements.txt

# Se der erro, tente:
pip3 install -r requirements.txt

# Ou instale manualmente:
pip install discord.py python-dotenv aiosqlite qrcode Pillow
```

### 6️⃣ Configurar .env

Crie arquivo `.env` na raiz:
```env
DISCORD_TOKEN=SEU_TOKEN_AQUI
APPLICATION_ID=SEU_APPLICATION_ID_AQUI
```

### 7️⃣ Criar __init__.py

Crie arquivo vazio `cogs/__init__.py`:
```bash
# Windows
type nul > cogs/__init__.py

# Linux/Mac
touch cogs/__init__.py
```

### 8️⃣ Executar o Bot

```bash
# Execute o bot
python bot.py

# Ou
python3 bot.py
```

**Primeira execução:**
- O bot criará o banco de dados automaticamente
- Comandos serão sincronizados (pode levar alguns minutos)
- Aguarde a mensagem "Bot está online!"

## 🌐 Deploy em Servidor

### Opção 1: VPS (Recomendado)

**Serviços sugeridos:**
- DigitalOcean
- Linode
- AWS EC2
- Google Cloud

**Setup no servidor:**
```bash
# Conecte via SSH
ssh usuario@seu-servidor

# Atualize o sistema
sudo apt update && sudo apt upgrade -y

# Instale Python e dependências
sudo apt install python3 python3-pip git -y

# Clone seu repositório
git clone https://github.com/seu-usuario/bot-apostas-discord.git
cd bot-apostas-discord

# Instale dependências
pip3 install -r requirements.txt

# Configure .env
nano .env
# Cole suas credenciais e salve (Ctrl+X, Y, Enter)

# Execute o bot em background
nohup python3 bot.py &

# Ou use screen para gerenciar
screen -S betting-bot
python3 bot.py
# Ctrl+A+D para desanexar
```

### Opção 2: Heroku (Gratuito)

```bash
# Instale Heroku CLI
# https://devcenter.heroku.com/articles/heroku-cli

# Login
heroku login

# Crie app
heroku create nome-do-seu-bot

# Configure variáveis
heroku config:set DISCORD_TOKEN=seu_token
heroku config:set APPLICATION_ID=seu_id

# Crie Procfile
echo "worker: python bot.py" > Procfile

# Deploy
git init
git add .
git commit -m "Initial commit"
git push heroku main

# Ative worker
heroku ps:scale worker=1
```

### Opção 3: Replit (Mais Fácil)

1. Acesse: https://replit.com
2. Crie novo Repl (Python)
3. Importe arquivos
4. Configure Secrets:
   - Key: `DISCORD_TOKEN` Value: seu_token
   - Key: `APPLICATION_ID` Value: seu_id
5. Clique em "Run"

## 🔄 Manter Bot Online 24/7

### Usando systemd (Linux)

Crie arquivo de serviço:
```bash
sudo nano /etc/systemd/system/betting-bot.service
```

Cole este conteúdo:
```ini
[Unit]
Description=Discord Betting Bot
After=network.target

[Service]
Type=simple
User=seu-usuario
WorkingDirectory=/caminho/para/bot-apostas-discord
ExecStart=/usr/bin/python3 /caminho/para/bot-apostas-discord/bot.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Ative o serviço:
```bash
sudo systemctl daemon-reload
sudo systemctl enable betting-bot
sudo systemctl start betting-bot

# Ver status
sudo systemctl status betting-bot

# Ver logs
sudo journalctl -u betting-bot -f
```

### Usando PM2 (Node.js Process Manager)

```bash
# Instale PM2
npm install -g pm2

# Inicie o bot
pm2 start bot.py --name betting-bot --interpreter python3

# Configurar para iniciar no boot
pm2 startup
pm2 save

# Monitorar
pm2 monit

# Ver logs
pm2 logs betting-bot
```

## 🔧 Configuração Pós-Deploy

### 1. Configure o Servidor Discord

Execute no Discord:
```
/config_categoria #apostas
/config_logs #logs-bot
/config_mediador @Mediador
/config_taxa tipo:Fixa valor:5
/config_cor #7289DA
/config_premio 100
/config_fila modo:Rodízio
```

### 2. Adicione Itens à Loja

```
/adicionar_item nome:"VIP Mensal" tipo:Cargo preco:1000 cargo:@VIP descricao:"Acesso VIP por 30 dias"
/adicionar_item nome:"Boost Premium" tipo:Virtual preco:500 descricao:"Dobra suas recompensas por 7 dias"
```

### 3. Teste Funcionalidades

1. **Teste de Fila:**
   - `/entrar_fila` (com cargo mediador)
   - `/ver_fila`
   - `/sair_fila`

2. **Teste de Aposta:**
   - `/criar_aposta tipo:"2v2" jogadores:2 valores:"10, 20, 50"`

3. **Teste de Perfil:**
   - `/perfil`
   - `/ranking`

4. **Teste de Loja:**
   - `/loja`
   - `/dar_moedas usuario:@você quantidade:1000`
   - `/comprar item_id:1`

## 📊 Monitoramento

### Logs do Bot

O bot gera logs automaticamente no canal configurado. Para logs de sistema:

```bash
# Ver logs em tempo real
tail -f nohup.out

# Ou com systemd
sudo journalctl -u betting-bot -f

# Ou com PM2
pm2 logs betting-bot
```

### Backup do Banco de Dados

**Automático:**
```bash
# Crie script de backup
nano backup.sh
```

```bash
#!/bin/bash
BACKUP_DIR="/caminho/para/backups"
DATE=$(date +%Y%m%d_%H%M%S)
cp betting_bot.db "$BACKUP_DIR/betting_bot_$DATE.db"
# Manter apenas últimos 7 backups
ls -t $BACKUP_DIR/betting_bot_*.db | tail -n +8 | xargs rm -f
```

```bash
# Tornar executável
chmod +x backup.sh

# Adicionar ao cron (diário às 3h)
crontab -e
0 3 * * * /caminho/para/backup.sh
```

**Manual:**
```bash
cp betting_bot.db betting_bot_backup_$(date +%Y%m%d).db
```

## 🐛 Troubleshooting Comum

### Bot não inicia

**Erro: "Token inválido"**
```bash
# Verifique .env
cat .env
# Regenere token no Discord Developer Portal
```

**Erro: "ModuleNotFoundError"**
```bash
# Reinstale dependências
pip3 install -r requirements.txt --upgrade
```

### Comandos não aparecem

```bash
# Aguarde sincronização (pode levar 1 hora)
# Ou force kick/rejoin do bot no servidor
# Verifique permissões do bot
```

### Banco de dados corrompido

```bash
# Restaure backup
cp betting_bot_backup_YYYYMMDD.db betting_bot.db

# Ou recrie
rm betting_bot.db
python3 bot.py
# Banco será recriado automaticamente
```

### Bot desconecta frequentemente

```bash
# Verifique conexão de internet
ping discord.com

# Verifique recursos do servidor
htop

# Aumente restart delay no systemd
RestartSec=30
```

## 🔒 Segurança

### Proteções Essenciais

1. **Nunca compartilhe o token**
   - Adicione .env ao .gitignore
   - Use variáveis de ambiente

2. **Permissões mínimas**
   - Configure apenas permissões necessárias
   - Revise regularmente

3. **Atualizações**
   ```bash
   # Atualize dependências regularmente
   pip3 install -r requirements.txt --upgrade
   ```

4. **Firewall**
   ```bash
   # Configure firewall se necessário
   sudo ufw enable
   sudo ufw allow 22/tcp
   ```

### .gitignore Recomendado

```gitignore
# Ambiente
.env
*.env

# Banco de dados
*.db
*.sqlite
*.sqlite3

# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
venv/
env/

# Logs
*.log
nohup.out

# Backups
backups/
*.backup

# IDE
.vscode/
.idea/
*.swp
*.swo
```

## 📈 Otimização

### Performance

1. **Índices do Banco:**
   ```sql
   CREATE INDEX idx_user_guild ON user_profiles(user_id, guild_id);
   CREATE INDEX idx_guild_queue ON mediator_queue(guild_id, position);
   ```

2. **Cache:**
   - Considere usar Redis para cache
   - Implemente caching de configurações

3. **Concorrência:**
   - Bot já usa async/await
   - Considere sharding para >2500 servidores

### Escalabilidade

Para múltiplos servidores:
```python
# Em bot.py, adicione sharding se necessário
# Para bots em 2500+ servidores

from discord import AutoShardedClient

class BettingBot(commands.AutoShardedBot):
    # ... resto do código
```

## 📞 Suporte e Manutenção

### Checklist de Manutenção Semanal

- [ ] Verificar logs de erros
- [ ] Backup do banco de dados
- [ ] Atualizar dependências se necessário
- [ ] Verificar uso de recursos
- [ ] Testar comandos principais
- [ ] Revisar logs do servidor

### Atualizações do Bot

```bash
# Backup antes de atualizar
cp betting_bot.db betting_bot.db.backup

# Atualize código
git pull

# Atualize dependências
pip3 install -r requirements.txt --upgrade

# Reinicie bot
sudo systemctl restart betting-bot
# Ou
pm2 restart betting-bot
```

## 🎉 Conclusão

Seu bot agora está pronto para uso em produção! 

**Próximos passos:**
1. Configure todas as opções do servidor
2. Adicione itens à loja
3. Treine mediadores
4. Monitore uso e feedback
5. Ajuste conforme necessário

**Recursos úteis:**
- Discord.py Docs: https://discordpy.readthedocs.io/
- Discord Developer Portal: https://discord.com/developers/
- SQLite Docs: https://www.sqlite.org/docs.html

---

**Desenvolvido com ❤️ | Boa sorte com seu bot de apostas!**