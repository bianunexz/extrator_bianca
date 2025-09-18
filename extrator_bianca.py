# 1. Imports e configurações
# Importa a biblioteca 'time', que permite fazer pausas no código.
import time
# Importa a biblioteca 'pandas', usada para criar tabelas de dados e salvar em CSV.
import pandas as pd
# Importa 'datetime' para registrar a data e hora em que os dados foram coletados.
from datetime import datetime
# Importa a biblioteca 'requests', para fazer requisições web de forma mais rápida.
import requests

# Importa as ferramentas da biblioteca Selenium para controlar um navegador web.
from selenium import webdriver
from selenium.webdriver.common.by import By # Para localizar elementos por ID, CSS, etc.
from selenium.webdriver.common.keys import Keys # Para simular o uso de teclas como "Enter".
from selenium.webdriver.chrome.service import Service as ChromeService # Para gerenciar o serviço do Chrome.
from selenium.webdriver.chrome.options import Options as ChromeOptions # Para definir opções no navegador.
from selenium.webdriver.support.ui import WebDriverWait # Para fazer o código esperar por certas condições.
from selenium.webdriver.support import expected_conditions as EC # Define as condições de espera (ex: elemento clicável).
from selenium.common.exceptions import TimeoutException # Para tratar erros quando a espera excede o tempo limite.

# Importa uma ferramenta que gerencia e instala o driver do Chrome automaticamente.
from webdriver_manager.chrome import ChromeDriverManager

# Importa a biblioteca para "ler" o código HTML das páginas e extrair informações.
from bs4 import BeautifulSoup

# Define a classe principal do nosso "robô" extrator.
class LetrasScraper:
    """
    Uma classe para extrair dados de músicas (letras, visualizações, etc.)
    do site Letras.mus.br para um artista específico.
    """
    # Define a URL base do site que será acessado.
    BASE_URL = "https://www.letras.mus.br"

    # Método de inicialização, executado sempre que um novo "robô" é criado.
    def __init__(self, artist_name: str):
        # Guarda o nome do artista que o usuário digitou.
        self.artist_name = artist_name
        # Prepara uma variável para guardar a URL da página do artista.
        self.artist_url = ""
        # Cria uma lista vazia para armazenar os dados de todas as músicas.
        self.songs_data = []
        # Chama a função interna para configurar e abrir o navegador Chrome.
        self.driver = self._setup_driver()
        # Inicia uma "sessão" para fazer requisições web de forma mais eficiente.
        self.session = requests.Session()
        # Configura a sessão para se parecer com um navegador comum, para evitar bloqueios.
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        })

    # Método que prepara e abre a janela do navegador.
    def _setup_driver(self) -> webdriver.Chrome:
        """Configura e inicializa o navegador Chrome com Selenium."""
        # Mostra uma mensagem no terminal informando a etapa atual.
        print("Configurando o navegador...")
        # Cria um objeto para definir as opções do Chrome.
        chrome_options = ChromeOptions()
        # Adiciona uma opção para que a janela do navegador abra já maximizada.
        chrome_options.add_argument("--start-maximized")
        # Instala/atualiza o driver do Chrome automaticamente e inicia o serviço.
        service = ChromeService(ChromeDriverManager().install())
        # Cria uma instância do navegador Chrome com as opções definidas, que será controlada pelo código.
        driver = webdriver.Chrome(service=service, options=chrome_options)
        # Retorna o navegador pronto para ser usado.
        return driver

    # Método que busca pelo artista no site.
    def search_artist(self) -> bool:
        """Navega até o site, busca pelo artista e acessa sua página principal."""
        # Mostra uma mensagem no terminal sobre qual artista está sendo buscado.
        print(f"Buscando pelo artista: {self.artist_name}...")
        # Inicia um bloco 'try' para lidar com possíveis erros (ex: página demorar a carregar).
        try:
            # Ordena que o navegador acesse a URL principal do site Letras.
            self.driver.get(self.BASE_URL)
            
            # Espera até 10 segundos para que o campo de busca (com ID "headerInput") apareça.
            search_field = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.ID, "headerInput"))
            )
            
            # Digita o nome do artista no campo de busca.
            search_field.send_keys(self.artist_name)
            # Simula o aperto da tecla "Enter" para realizar a busca.
            search_field.send_keys(Keys.ENTER)
            
            # Mostra uma mensagem no terminal.
            print("Aguardando carregamento da página de busca...")
            
            # Tenta encontrar o link do artista na página de resultados da busca.
            try:
                # Espera até 10 segundos pelo primeiro link de resultado (com a classe "gs-title") se tornar clicável.
                artist_link = WebDriverWait(self.driver, 10).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, "a.gs-title"))
                )
                # Se encontrou o link, mostra uma mensagem.
                print("Artista encontrado na busca. Clicando no link...")
                # Clica no link para ir para a página do artista.
                artist_link.click()
            # Se o link não for encontrado no tempo limite, executa este bloco.
            except TimeoutException:
                # Mostra uma mensagem de erro.
               print("Não foi possível encontrar o link do artista na página de busca.")
               # Retorna False, indicando que a busca falhou.
               return False

            # Faz uma pausa de 3 segundos para garantir que a nova página carregue completamente.
            time.sleep(3) 
            
            # Pega a URL da página atual e a guarda na variável da classe.
            self.artist_url = self.driver.current_url
            
            # Mostra a URL da página do artista que foi encontrada.
            print(f"Página do artista encontrada: {self.artist_url}")
            # Retorna True, indicando que o processo foi bem-sucedido até aqui.
            return True

        # Se a espera pelo campo de busca inicial falhar, executa este bloco.
        except TimeoutException:
            # Mostra uma mensagem de erro detalhada.
            print(f"Erro: Campo de busca não encontrado ou artista '{self.artist_name}' não localizado.")
            # Retorna False, indicando a falha.
            return False

    # Método para pegar a lista completa de músicas da página do artista.
    def get_songs_list(self) -> list:
        """Extrai a lista de todas as músicas da página do artista."""
        # Mostra uma mensagem da etapa atual.
        print("Coletando a lista de músicas...")
        # Cria uma lista vazia para armazenar os dados básicos de cada música.
        songs_list = []
        # Inicia um bloco 'try' para tratar possíveis erros nesta etapa.
        try:
            # Mostra uma mensagem informando sobre a rolagem.
            print("Rolando a página para carregar todas as músicas. Isso pode levar um momento...")
            # Pega a altura total da página antes de começar a rolar.
            last_height = self.driver.execute_script("return document.body.scrollHeight")
            # Inicia um loop que continuará enquanto a página estiver crescendo.
            while True:
                # Executa um comando JavaScript para rolar até o final da página.
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                # Espera 2 segundos para o novo conteúdo carregar.
                time.sleep(2)
                # Pega a nova altura da página.
                new_height = self.driver.execute_script("return document.body.scrollHeight")
                # Se a altura não mudou, significa que todas as músicas foram carregadas.
                if new_height == last_height:
                    # Encerra o loop.
                    break
                # Atualiza a altura para a próxima verificação.
                last_height = new_height
            
            # Mostra uma mensagem informando que a leitura do HTML vai começar.
            print("Leitura do conteúdo da página...")
            # Pega todo o código HTML da página e o prepara para ser analisado.
            soup = BeautifulSoup(self.driver.page_source, 'html.parser')
            
            # Usa um seletor CSS para encontrar todos os links que têm a classe 'songList-table-songName'.
            song_items = soup.select("a.songList-table-songName")

            # Verifica se a lista de músicas encontrada não está vazia.
            if not song_items:
                # Se estiver vazia, mostra um aviso de que nada foi encontrado.
                print("AVISO: Nenhuma música foi encontrada com o seletor 'a.songList-table-songName'.")
                # Avisa que a estrutura do site pode ter mudado.
                print("O HTML do site pode ter mudado. Verifique o seletor novamente.")
                # Retorna uma lista vazia para encerrar a coleta.
                return []

            # Inicia um loop para percorrer cada música encontrada.
            for item in song_items:
                # Extrai o texto do link, que é o título da música.
                title = item.get_text(strip=True)
                # Extrai o atributo 'href', que é o link para a página da música.
                url = item.get("href")
                # Garante que o título e a URL existem e que a URL não é um link de javascript.
                if title and url and not url.startswith('javascript'):
                    # Adiciona os dados da música em um dicionário dentro da lista principal.
                    songs_list.append({
                        'url': self.BASE_URL + url,       # Monta a URL completa.
                        'título': title,                  # Guarda o título.
                        'artista': self.artist_name       # Guarda o nome do artista.
                    })
            
            # Mostra no terminal quantas músicas foram encontradas.
            print(f"Encontradas {len(songs_list)} músicas.")
            # Retorna a lista com todas as músicas.
            return songs_list

        # Se ocorrer qualquer erro durante o processo, executa este bloco.
        except Exception as e:
            # Mostra uma mensagem de erro.
            print(f"Ocorreu um erro ao extrair a lista de músicas: {e}")
            # Retorna uma lista vazia.
            return []
            
    # Método para pegar os detalhes de uma música específica.
    def get_song_details(self, song_info: dict):
        """Acessa a página de uma música e extrai a letra, visualizações e composição."""
        # Inicia um bloco 'try' para lidar com erros de conexão ou de página.
        try:
            # Acessa a URL da música usando o 'requests' (mais rápido que o Selenium).
            response = self.session.get(song_info['url'], timeout=10)
            # Verifica se a página retornou um erro (como 404 - Página Não Encontrada).
            response.raise_for_status()
            # Pega o HTML da página da música e o prepara para análise.
            soup = BeautifulSoup(response.content, 'html.parser')

            # Bloco 'try' para extrair a letra.
            try:
                # Encontra a parte do HTML (div) com a classe 'lyric-original'.
                letra_div = soup.find("div", class_="lyric-original")
                # Se a div da letra for encontrada...
                if letra_div:
                    # Pega o texto de cada parágrafo (<p>) de dentro da div.
                    lyrics_parts = [p.get_text(separator='\n') for p in letra_div.find_all('p')]
                    # Junta todos os parágrafos e guarda no dicionário da música.
                    song_info['letra'] = '\n\n'.join(lyrics_parts).strip()
                # Se a div não for encontrada...
                else:
                    # Guarda a informação de que a letra não foi encontrada.
                    song_info['letra'] = "Letra não encontrada"
            # Se ocorrer um erro durante a extração da letra...
            except AttributeError:
                # Guarda a informação de que a letra não foi encontrada.
                song_info['letra'] = "Letra não encontrada"
            
            # Bloco 'try' para extrair o número de visualizações.
            try:
                # Encontra a parte do HTML (div) que contém as informações do cabeçalho.
                views_div = soup.find("div", class_="head-info")
                # Se a div for encontrada, extrai o texto dela.
                song_info['visualizações'] = views_div.get_text(strip=True) if views_div else "Não informado"
            # Se ocorrer um erro durante a extração das visualizações...
            except AttributeError:
                # Guarda a informação de que as visualizações não foram encontradas.
                song_info['visualizações'] = "Não informado"

            # Bloco 'try' para extrair o nome do compositor.
            try:
                # Encontra a parte do HTML (div) que contém a composição.
                composition_div = soup.find("div", class_="lyric-info-composition")
                # Extrai o texto, remove a palavra "Composição:" e limpa espaços extras.
                composition_text = composition_div.get_text(strip=True).replace('Composição:', '').strip()
                # Guarda o nome do compositor, se existir.
                song_info['composição'] = composition_text if composition_text else "Não informado"
            # Se ocorrer um erro durante a extração da composição...
            except AttributeError:
                # Guarda a informação de que a composição não foi encontrada.
                song_info['composição'] = "Não informado"

        # Se houver um erro de conexão ao tentar acessar a URL da música...
        except requests.RequestException as e:
            # Mostra uma mensagem de erro.
            print(f"\nErro ao acessar a URL {song_info['url']}: {e}")
            # Preenche os dados da música com mensagens de erro.
            song_info.update({'letra': "Erro", 'visualizações': "Erro", 'composição': "Erro"})

        # Retorna o dicionário da música com todos os detalhes preenchidos.
        return song_info

    # Método para salvar todos os dados coletados em um arquivo CSV.
    def save_to_csv(self):
        """Salva todos os dados coletados em um arquivo CSV."""
        # Verifica se a lista principal de dados está vazia.
        if not self.songs_data:
            # Se estiver, avisa o usuário e para a execução.
            print("Nenhum dado para salvar.")
            return
            
        # Cria um nome de arquivo "seguro", removendo caracteres inválidos do nome do artista.
        safe_artist_name = "".join(c for c in self.artist_name if c.isalnum() or c in (' ', '_')).rstrip()
        safe_artist_name = safe_artist_name.replace(' ', '_').lower()
        # Monta o nome final do arquivo CSV.
        filename = f"letras_{safe_artist_name}.csv"
        # Mostra uma mensagem informando que os dados serão salvos.
        print(f"\nSalvando dados em '{filename}'...")
        
        # Converte a lista de dicionários em uma tabela (DataFrame) usando o pandas.
        df = pd.DataFrame(self.songs_data)
        # Adiciona uma nova coluna com a data e hora exatas da extração.
        df['extraído_em'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        # Define a ordem desejada para as colunas no arquivo final.
        cols = ['url', 'título', 'artista', 'letra', 'visualizações', 'composição', 'extraído_em']
        # Garante que todas as colunas existam, mesmo que vazias, para manter a consistência.
        for col in cols:
            if col not in df.columns:
                df[col] = None
        # Reorganiza as colunas do DataFrame na ordem definida.
        df = df[cols]
        
        # Salva a tabela em um arquivo CSV, com codificação correta para acentos e sem a coluna de índice.
        df.to_csv(filename, index=False, encoding='utf-8-sig')
        # Mostra uma mensagem de sucesso com o nome do arquivo.
        print(f"Dados salvos com sucesso em '{filename}'!")

    # Método principal que coordena todo o processo.
    def run(self, limit: int = None):
        """Executa o fluxo completo de extração de dados."""
        # Apenas continua se a busca pelo artista tiver sido bem-sucedida.
        if self.search_artist():
            # Chama o método para obter a lista de todas as músicas.
            songs = self.get_songs_list()
            # Se um limite foi especificado (para testes), reduz a lista a esse tamanho.
            if limit:
                songs = songs[:limit]
            
            # Verifica se a lista de músicas não está vazia.
            if songs:
                # Pega o número total de músicas para mostrar o progresso.
                total_songs = len(songs)
                # Imprime uma linha para separar visualmente as etapas.
                print("-" * 20)
                # Inicia um loop para passar por cada música e extrair seus detalhes.
                for i, song in enumerate(songs, 1):
                    # Mostra o progresso no terminal (ex: "Extraindo 1/150: ...").
                    print(f"Extraindo {i}/{total_songs}: {song['título']}")
                    # Chama o método que busca os detalhes (letra, views, etc.) da música atual.
                    detailed_song_info = self.get_song_details(song)
                    # Adiciona o dicionário com todos os detalhes à lista de dados principal.
                    self.songs_data.append(detailed_song_info)
                    # Faz uma pequena pausa para não sobrecarregar o site.
                    time.sleep(0.2)
        
        # Ao final de todo o processo, fecha a janela do navegador.
        self.driver.quit()
        # Mostra uma mensagem confirmando o fechamento.
        print("Navegador fechado.")

# Define a função principal que inicia o programa.
def main():
    """Função principal que orquestra a execução do script."""
    # Mostra um título para o programa no terminal.
    print("--- Extrator de Letras de Músicas - Letras.mus.br ---")
    # Pede para o usuário digitar o nome do artista.
    artist_input = input("Digite o nome do artista que você deseja pesquisar: ")
    
    # Verifica se o usuário não digitou nada (apenas espaços ou apertou Enter).
    if not artist_input.strip():
        # Se for o caso, mostra um erro e encerra o programa.
        print("Nome do artista não pode ser vazio.")
        return
        
    # Cria uma instância do nosso robô, passando o nome do artista.
    scraper = LetrasScraper(artist_name=artist_input)
    # Chama o método 'run' para começar a extração.
    scraper.run() 
    # Depois que a extração terminar, chama o método para salvar os dados.
    scraper.save_to_csv()

# Ponto de entrada do script: este bloco só é executado quando o arquivo é rodado diretamente.
if __name__ == "__main__":
    # Chama a função principal para dar início ao programa.
    main()