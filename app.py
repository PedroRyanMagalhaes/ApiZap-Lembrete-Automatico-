# enviar_lembrete.py (versão com data e hora separadas)

import gspread
from oauth2client.service_account import ServiceAccountCredentials
import datetime
from twilio.rest import Client
import config  # Certifique-se de que o arquivo config.py está no mesmo diretório

# --- 1. CONFIGURAÇÕES DO GOOGLE SHEETS ---
NOME_DA_PLANILHA = 'Agenda'
ARQUIVO_CREDENCIAS_JSON = config.CREDENCIAS_JSON  # Certifique-se de que o arquivo JSON está no mesmo diretório

# --- 2. CONFIGURAÇÕES DA TWILIO ---
ACCOUNT_SID = config.ACCOUNT_SID # SUBSTITUA PELO SEU ACCOUNT SID
AUTH_TOKEN = config.AUTH_TOKEN                 # SUBSTITUA PELO SEU AUTH TOKEN
TWILIO_WHATSAPP_NUMBER = config.TWILIO_WHATSAPP_NUMBER # SUBSTITUA PELO NÚMERO DO SANDBOX

def buscar_agendamentos_de_amanha():
    """Busca na Planilha Google os agendamentos de amanhã com status PENDENTE."""
    try:
        scope = ["https://spreadsheets.google.com/feeds", 'https://www.googleapis.com/auth/spreadsheets',
                 "https://www.googleapis.com/auth/drive.file", "https://www.googleapis.com/auth/drive"]
        creds = ServiceAccountCredentials.from_json_keyfile_name(ARQUIVO_CREDENCIAS_JSON, scope)
        client = gspread.authorize(creds)
        
        sheet = client.open(NOME_DA_PLANILHA).sheet1
        print(">>> Acesso à planilha Google realizado com sucesso!")
        
        todos_registros = sheet.get_all_records()
        agendamentos_para_enviar = []
        amanha = (datetime.date.today() + datetime.timedelta(days=1))

        for indice, registro in enumerate(todos_registros):
            if str(registro.get('status_lembrete', '')).upper() == 'PENDENTE':
                try:
                    # MUDANÇA AQUI: Agora lemos o formato DD/MM/AAAA
                    data_str = str(registro['data_consulta'])
                    data_consulta_obj = datetime.datetime.strptime(data_str, '%d/%m/%Y').date()
                    
                    if data_consulta_obj == amanha:
                        registro['linha'] = indice + 2 
                        agendamentos_para_enviar.append(registro)
                except (ValueError, TypeError):
                    print(f"Aviso: Ignorando linha {indice+2} por formato de data inválido: {registro.get('data_consulta')}")
        
        return agendamentos_para_enviar

    except Exception as e:
        print(f"!!! ERRO ao acessar o Google Sheets: {e}")
        return []

def enviar_mensagem_whatsapp_twilio(cliente_telefone, nome_cliente, data_consulta, hora_consulta):
    """Envia a mensagem de lembrete usando a API da Twilio."""
    # MUDANÇA AQUI: Recebemos data e hora separadas
    corpo_mensagem = (
        f"Olá, {nome_cliente}! Este é um lembrete de teste da sua consulta agendada para "
        f"amanhã, dia {data_consulta} às {hora_consulta}."
    )
    
    try:
        client = Client(ACCOUNT_SID, AUTH_TOKEN)
        message = client.messages.create(
            from_=TWILIO_WHATSAPP_NUMBER,
            body=corpo_mensagem,
            to=f'whatsapp:+{cliente_telefone}'
        )
        print(f">>> Mensagem de teste enviada para {nome_cliente}. SID: {message.sid}")
        return True
    except Exception as e:
        print(f"!!! ERRO ao enviar mensagem via Twilio para {nome_cliente}: {e}")
        return False
        
def atualizar_status_lembrete_sheets(linha):
    """Atualiza a célula de status na planilha para 'ENVIADO'."""
    scope = ["https://spreadsheets.google.com/feeds", 'https://www.googleapis.com/auth/spreadsheets',
             "https://www.googleapis.com/auth/drive.file", "https://www.googleapis.com/auth/drive"]
    creds = ServiceAccountCredentials.from_json_keyfile_name(ARQUIVO_CREDENCIAS_JSON, scope)
    client = gspread.authorize(creds)
    sheet = client.open(NOME_DA_PLANILHA).sheet1
    
    # MUDANÇA AQUI: A coluna de status agora é a 5ª (E)
    sheet.update_cell(linha, 5, 'ENVIADO') 
    print(f">>> Status atualizado para 'ENVIADO' na linha: {linha}")


# --- FLUXO PRINCIPAL ---
if __name__ == "__main__":
    print("--- Iniciando script de lembretes ---")
    agendamentos = buscar_agendamentos_de_amanha()
    
    if not agendamentos:
        print(">>> Nenhum agendamento encontrado para amanhã com status PENDENTE.")
    else:
        print(f">>> Encontrados {len(agendamentos)} agendamentos. Enviando...")
        for agendamento in agendamentos:
            # MUDANÇA AQUI: Passamos a hora também para a função de envio
            sucesso = enviar_mensagem_whatsapp_twilio(
                agendamento['telefone_cliente'],
                agendamento['nome_cliente'],
                agendamento['data_consulta'],
                agendamento['hora_consulta']
            )
            if sucesso:
                atualizar_status_lembrete_sheets(agendamento['linha'])

    print("--- Script finalizado ---")