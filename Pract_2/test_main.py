import io
import json
import ssl
import unittest
import urllib.error
from contextlib import redirect_stdout
from unittest.mock import patch
from urllib.parse import urlsplit, parse_qs

from main import (
    Article, WikipediaClient, ResponseParser,
    ConsoleUI, BrowserService, Application
)


SAMPLE = json.dumps({"query": {"search": [
    {"title": "ЛЭТИ", "pageid": 12345},
    {"title": "Python", "pageid": 67890}
]}} , ensure_ascii=False)


class WikipediaTests(unittest.TestCase):
    def test_article(self):
        article = Article("ЛЭТИ", 12345)
        self.assertEqual(article.title, "ЛЭТИ")
        self.assertEqual(article.page_id, 12345)

    @patch("main.urllib.request.urlopen")
    def test_url_encoding(self, urlopen):
        urlopen.return_value.__enter__.return_value.read.return_value = b'{}'
        query = "ЛЭТИ & Python+?"
        WikipediaClient().search(query)
        request = urlopen.call_args.args[0]
        parts = urlsplit(request.full_url)
        self.assertEqual(parts.netloc, "ru.wikipedia.org")
        self.assertEqual(parts.scheme, "https")
        self.assertEqual(parts.path, "/w/api.php")
        self.assertEqual(parse_qs(parts.query), {
            "action": ["query"], "list": ["search"],
            "format": ["json"], "utf8": ["1"],
            "srsearch": [query], "srlimit": ["10"]
        })

    @patch("main.urllib.request.urlopen")
    def test_server_response(self, urlopen):
        response = urlopen.return_value.__enter__.return_value
        response.read.return_value = SAMPLE.encode("utf-8")
        self.assertEqual(WikipediaClient().search("ЛЭТИ"), SAMPLE)
        context = urlopen.call_args.kwargs["context"]
        self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(context.check_hostname)
        self.assertEqual(urlopen.call_args.kwargs["timeout"], 30)
        urlopen.return_value.__exit__.assert_called_once()

    def test_parse_json(self):
        articles = ResponseParser().parse(SAMPLE)
        self.assertEqual(len(articles), 2)
        self.assertTrue(all(isinstance(a, Article) for a in articles))
        self.assertEqual([(a.title, a.page_id) for a in articles],
                         [("ЛЭТИ", 12345), ("Python", 67890)])

    def test_invalid_json(self):
        with self.assertRaises(json.JSONDecodeError):
            ResponseParser().parse("invalid JSON")

    def test_api_error(self):
        with self.assertRaisesRegex(ValueError, "Ошибка API"):
            ResponseParser().parse('{"error": {"code": "badvalue"}}')

    def test_no_results(self):
        self.assertEqual(ResponseParser().parse(
            '{"query": {"search": []}}'), [])

    def test_empty_query(self):
        app = Application()
        with patch("builtins.input", side_effect=["   ", "0"]), \
                patch.object(app.client, "search") as search, \
                redirect_stdout(io.StringIO()) as output:
            app.run()
        self.assertIn("Поисковый запрос не может быть пустым", output.getvalue())
        search.assert_not_called()

    def test_non_numeric_selection(self):
        article = Article("ЛЭТИ", 12345)
        with patch("builtins.input", side_effect=["abc", "1"]), \
                redirect_stdout(io.StringIO()) as output:
            self.assertIs(ConsoleUI().select_article([article]), article)
        self.assertIn("Необходимо ввести целое число", output.getvalue())

    def test_out_of_range_selection(self):
        article = Article("ЛЭТИ", 12345)
        with patch("builtins.input", side_effect=["0", "2", "-1", "1"]), \
                redirect_stdout(io.StringIO()) as output:
            self.assertIs(ConsoleUI().select_article([article]), article)
        self.assertEqual(output.getvalue().count("Статьи с таким номером нет"), 3)

    def test_valid_selection(self):
        articles = [Article("ЛЭТИ", 12345), Article("Python", 67890)]
        with patch("builtins.input", return_value="2"):
            self.assertIs(ConsoleUI().select_article(articles), articles[1])

    @patch("main.webbrowser.open", return_value=True)
    def test_browser_url(self, browser_open):
        with redirect_stdout(io.StringIO()) as output:
            BrowserService().open_article(Article("ЛЭТИ", 12345))
        browser_open.assert_called_once_with(
            "https://ru.wikipedia.org/w/index.php?curid=12345")
        self.assertIn("Статья открыта", output.getvalue())

    def test_network_error(self):
        app = Application()
        with patch("builtins.input", side_effect=["ЛЭТИ", "Python", "1", "0"]), \
                patch.object(app.client, "search", side_effect=[
                    urllib.error.URLError("offline"), SAMPLE]) as search, \
                patch.object(app.browser, "open_article") as browser, \
                redirect_stdout(io.StringIO()) as output:
            app.run()
        self.assertIn("Ошибка подключения", output.getvalue())
        self.assertEqual(search.call_count, 2)
        browser.assert_called_once()
        self.assertEqual(browser.call_args.args[0].page_id, 12345)

    def test_exit(self):
        app = Application()
        with patch("builtins.input", return_value="0") as user_input, \
                patch.object(app.client, "search") as search, \
                redirect_stdout(io.StringIO()):
            app.run()
        user_input.assert_called_once()
        search.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2, exit=False)
    input("\nНажмите Enter для выхода...")
