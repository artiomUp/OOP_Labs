import urllib.request
import urllib.parse
import urllib.error
import json
import webbrowser
import ssl
import certifi


class Article:
    def __init__(self, title, page_id):
        self.title = title
        self.page_id = page_id


class WikipediaClient:
    API_URL = "https://ru.wikipedia.org/w/api.php"

    def search(self, query):
        params = {
            "action": "query",
            "list": "search",
            "format": "json",
            "utf8": 1,
            "srsearch": query,
            "srlimit": 10
        }

        url = self.API_URL + "?" + urllib.parse.urlencode(params)

        request = urllib.request.Request(
            url,
            headers={"User-Agent": "StudentWikipediaSearch/1.0"}
        )

        context = ssl.create_default_context(cafile=certifi.where())

        with urllib.request.urlopen(
            request, timeout=30, context=context
        ) as response:
            return response.read().decode("utf-8")


class ResponseParser:
    def parse(self, response):
        data = json.loads(response)

        if "error" in data:
            raise ValueError("Ошибка API Википедии")

        articles = []

        for item in data["query"]["search"]:
            article = Article(
                item["title"],
                item["pageid"]
            )
            articles.append(article)

        return articles


class ConsoleUI:
    def get_query(self):
        return input("Введите поисковый запрос: ").strip()

    def show_articles(self, articles):
        print("\nРезультаты поиска:")

        for number, article in enumerate(articles, start=1):
            print(f"{number}. {article.title}")

    def select_article(self, articles):
        while True:
            try:
                number = int(input("\nВыберите номер статьи: "))

                if 1 <= number <= len(articles):
                    return articles[number - 1]

                print("Статьи с таким номером нет.")

            except ValueError:
                print("Необходимо ввести целое число.")


class BrowserService:
    def open_article(self, article):
        url = (
            "https://ru.wikipedia.org/w/index.php?curid="
            + str(article.page_id)
        )

        if webbrowser.open(url):
            print("Статья открыта в браузере.")
        else:
            print("Не удалось открыть браузер.")
            print("Ссылка:", url)


class Application:
    def __init__(self):
        self.client = WikipediaClient()
        self.parser = ResponseParser()
        self.ui = ConsoleUI()
        self.browser = BrowserService()

    def run(self):
        while True:
            print("\nПоиск по Википедии")
            print("Для выхода введите 0.")

            query = self.ui.get_query()

            if query == "0":
                break

            if not query:
                print("Поисковый запрос не может быть пустым.")
                continue

            try:
                response = self.client.search(query)
                articles = self.parser.parse(response)

                if not articles:
                    print("Ничего не найдено.")
                    continue

                self.ui.show_articles(articles)
                article = self.ui.select_article(articles)
                self.browser.open_article(article)

            except urllib.error.HTTPError as e:
                print(f"Ошибка HTTP: {e.code}")
                print(f"Причина: {e.reason}")

            except urllib.error.URLError as e:
                print(f"Ошибка подключения: {e.reason}")

            except TimeoutError:
                print("Превышено время ожидания ответа.")

            except (ValueError, KeyError, TypeError):
                print("Ошибка обработки ответа сервера.")

            except OSError:
                print("Ошибка при выполнении операции.")


if __name__ == "__main__":
    try:
        app = Application()
        app.run()
    except (KeyboardInterrupt, EOFError):
        print("\nПрограмма завершена.")
