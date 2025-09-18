import time          # pra dar pausas no código
import pandas as pd  # pandas cria tabelas e salva em CSV
from datetime import datetime  # pega data e hora da coleta
import requests      # pra puxar páginas da web

# Selenium controla o navegador
from selenium import webdriver
from selenium.webdriver.common.by import By   # localizar elementos na página
from selenium.webdriver.common.keys import Keys  # simular teclas como Enter
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.support.ui import WebDriverWait  # esperar algo carregar
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException  # erro se demorar demais

# instala e gerencia o driver do Chrome
from webdriver_manager.chrome import ChromeDriverManager

# pra ler e navegar no HTML
from bs4 import BeautifulSoup


# classe que cuida de todo o processo de extrair músicas do letras
class LetrasScraper:
    BASE_URL = "https://www.letras.mus.br"  # site base

    def __init__(self, artist_name: str):
        self.artist_name = artist_name   # nome do artista
        self.artist_url = ""             # url da página do artista
        self.songs_data = []             # onde vão ficar os dados das músicas
        self.driver = self._setup_driver()  # abre o navegador
        self.session = requests.Session()   # sessão pro requests
        self.session.headers.update({       # cabeçalho pra parecer navegador normal
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
        })

    def _setup_driver(self) -> webdriver.Chrome:
        print("Configurando o navegador...")
        chrome_options = ChromeOptions()
        chrome_options.add_argument("--start-maximized")  # abre maximizado
        service = ChromeService(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=chrome_options)
        return driver

    def search_artist(self) -> bool:
        # abre o site e procura o artista
        print(f"Buscando pelo artista: {self.artist_name}...")
        try:
            self.driver.get(self.BASE_URL)

            # espera o campo de busca aparecer
            search_field = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.ID, "headerInput"))
            )

            # digita o nome e dá enter
            search_field.send_keys(self.artist_name)
            search_field.send_keys(Keys.ENTER)

            print("Aguardando carregamento da página de busca...")

            try:
                # pega o primeiro link que aparece
                artist_link = WebDriverWait(self.driver, 10).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, "a.gs-title"))
                )
                print("Artista encontrado, entrando na página...")
                artist_link.click()
            except TimeoutException:
                print("Não achei o link do artista na busca.")
                return False

            time.sleep(3)  # dá um tempinho pra carregar
            self.artist_url = self.driver.current_url  # guarda a url do artista
            print(f"Página do artista: {self.artist_url}")
            return True

        except TimeoutException:
            print(f"Erro: campo de busca não encontrado ou artista '{self.artist_name}' não localizado.")
            return False

    def get_songs_list(self) -> list:
        # rola a página até aparecer todas as músicas
        print("Coletando a lista de músicas...")
        songs_list = []
        try:
            print("Rolando a página até carregar todas as músicas...")
            last_height = self.driver.execute_script("return document.body.scrollHeight")
            while True:
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(2)
                new_height = self.driver.execute_script("return document.body.scrollHeight")
                if new_height == last_height:
                    break
                last_height = new_height

            # pega o HTML da página
            soup = BeautifulSoup(self.driver.page_source, 'html.parser')
            song_items = soup.select("a.songList-table-songName")

            if not song_items:
                print("Nenhuma música encontrada. Pode ser que o HTML do site tenha mudado.")
                return []

            # monta a lista de músicas
            for item in song_items:
                title = item.get_text(strip=True)
                url = item.get("href")
                if title and url and not url.startswith('javascript'):
                    songs_list.append({
                        'url': self.BASE_URL + url,
                        'título': title,
                        'artista': self.artist_name
                    })

            print(f"Encontradas {len(songs_list)} músicas.")
            return songs_list

        except Exception as e:
            print(f"Erro ao extrair a lista de músicas: {e}")
            return []

    def get_song_details(self, song_info: dict):
        # pega letra, visualizações e composição de uma música
        try:
            response = self.session.get(song_info['url'], timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'html.parser')

            # letra
            try:
                letra_div = soup.find("div", class_="lyric-original")
                if letra_div:
                    lyrics_parts = [p.get_text(separator='\n') for p in letra_div.find_all('p')]
                    song_info['letra'] = '\n\n'.join(lyrics_parts).strip()
                else:
                    song_info['letra'] = "Letra não encontrada"
            except AttributeError:
                song_info['letra'] = "Letra não encontrada"

            # visualizações
            try:
                views_div = soup.find("div", class_="head-info")
                song_info['visualizações'] = views_div.get_text(strip=True) if views_div else "Não informado"
            except AttributeError:
                song_info['visualizações'] = "Não informado"

            # composição
            try:
                composition_div = soup.find("div", class_="lyric-info-composition")
                composition_text = composition_div.get_text(strip=True).replace('Composição:', '').strip()
                song_info['composição'] = composition_text if composition_text else "Não informado"
            except AttributeError:
                song_info['composição'] = "Não informado"

        except requests.RequestException as e:
            print(f"Erro ao acessar {song_info['url']}: {e}")
            song_info.update({'letra': "Erro", 'visualizações': "Erro", 'composição': "Erro"})

        return song_info

    def save_to_csv(self):
        # salva tudo em CSV
        if not self.songs_data:
            print("Nenhum dado para salvar.")
            return

        safe_artist_name = "".join(c for c in self.artist_name if c.isalnum() or c in (' ', '_')).rstrip()
        safe_artist_name = safe_artist_name.replace(' ', '_').lower()
        filename = f"letras_{safe_artist_name}.csv"

        print(f"Salvando em '{filename}'...")

        df = pd.DataFrame(self.songs_data)
        df['extraído_em'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        # garante ordem das colunas
        cols = ['url', 'título', 'artista', 'letra', 'visualizações', 'composição', 'extraído_em']
        for col in cols:
            if col not in df.columns:
                df[col] = None
        df = df[cols]

        df.to_csv(filename, index=False, encoding='utf-8-sig')
        print(f"Arquivo salvo: '{filename}'")

    def run(self, limit: int = None):
        # executa o fluxo completo
        if self.search_artist():
            songs = self.get_songs_list()
            if limit:
                songs = songs[:limit]

            if songs:
                total_songs = len(songs)
                print("-" * 20)
                for i, song in enumerate(songs, 1):
                    print(f"Extraindo {i}/{total_songs}: {song['título']}")
                    detailed_song_info = self.get_song_details(song)
                    self.songs_data.append(detailed_song_info)
                    time.sleep(0.2)

        self.driver.quit()
        print("Navegador fechado.")


def main():
    print("--- Extrator de Letras de Músicas ---")
    artist_input = input("Digite o nome do artista: ")

    if not artist_input.strip():
        print("Nome do artista não pode ser vazio.")
        return

    scraper = LetrasScraper(artist_name=artist_input)
    scraper.run()
    scraper.save_to_csv()


if __name__ == "__main__":
    main()
