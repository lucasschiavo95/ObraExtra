import os
import uuid
from pathlib import Path

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from playwright.sync_api import expect, sync_playwright


class BrowserWorkflow(StaticLiveServerTestCase):
    def test_proposal_flow(self):
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path=os.getenv("CHROMIUM"))
            t = b.new_page(viewport={"width": 1280, "height": 800})
            g = b.new_page(viewport={"width": 375, "height": 810})
            errors = []
            for page in [t, g]:
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.on("dialog", lambda d: d.accept())
                page.set_default_timeout(3000)

            def fill(page, *args):
                for i, v in enumerate(args):
                    page.locator("input:visible,textarea:visible").nth(i).fill(v)

            def click(page, txt):
                page.get_by_text(txt, exact=True).first.click()

            def check(page):
                self.assertTrue(
                    page.evaluate("document.body.scrollWidth<=innerWidth"), page.url
                )
                assert page.locator("h1").count()

            def capture(page, name):
                check(page)
                if folder := os.getenv("SCREENSHOTS"):
                    Path(folder).mkdir(parents=True, exist_ok=True)
                    page.screenshot(
                        path=Path(folder) / (name + ".png"),
                        full_page=True,
                        caret="hide",
                        mask=[page.locator("#url")],
                        mask_color="#dce9de",
                    )

            t.goto(self.live_server_url + "/entrar/")
            capture(t, "01-entrada")
            click(t, "Criar conta")
            name = uuid.uuid4().hex[:10]
            pw = uuid.uuid4().hex
            fill(t, name, "conta@example.org", pw, pw)
            click(t, "Criar conta")
            click(t, "Minha conta")
            fill(t, "Jardim Reformas", "contato@example.org")
            click(t, "Salvar perfil")
            expect(t.locator("[role=status]")).to_contain_text("Perfil salvo")
            click(t, "← Minhas obras")
            click(t, "Cadastrar obra →")
            fill(t, "Residência Jardim", "Carla Mendes", "27.500,50")
            capture(t, "02-obra")
            click(t, "Salvar obra")
            click(t, "＋ Novo adicional")
            fill(
                t,
                "Revestimento da suíte",
                "Assentamento de porcelanato na parede do box, incluindo argamassa e rejunte. Prazo de dois dias úteis após a aprovação.",
                "500",
                "850,25",
            )
            expect(t.locator("#sum")).to_contain_text("1.350,25")
            capture(t, "03-adicional")
            click(t, "Emitir proposta")
            t.wait_for_selector("#url")
            capture(t, "04-link")
            g.goto(t.locator("#url").input_value())
            check(g)
            expect(g.locator(".issuer")).to_contain_text("Jardim Reformas")
            fill(g, "Carla Mendes", "De acordo com o prazo.")
            capture(g, "05-cliente")
            click(g, "Aprovar proposta")
            g.wait_for_selector(".Aprovado")
            capture(g, "06-aprovacao")
            t.reload()
            fillval = t.locator("#id_value")
            fillval.fill("100,25")
            t.locator("#id_method").select_option("Pix")
            capture(t, "07-parcela")
            click(t, "Registrar recebimento")
            expect(t.locator("body")).to_contain_text("1.250,00")
            g.reload()
            expect(g.locator("body")).to_contain_text("1.250,00")
            capture(g, "08-saldo")
            assert len(t.pdf()) > 1000
            t.locator(".sheet a").first.click()
            t.wait_for_load_state("load")
            capture(t, "09-painel")
            t.set_viewport_size({"width": 360, "height": 750})
            check(t)
            t.locator("#search").fill("teste")
            expect(t.locator("#empty")).to_be_visible()
            click(t, "Limpar filtros")
            expect(t.locator("#search")).to_have_value("")
            t.locator("#search").fill("suite")
            expect(t.locator(".item")).to_be_visible()
            t.locator("#filter").select_option(label="Pendente")
            expect(t.locator("#empty")).to_be_visible()
            t.locator("#filter").select_option(label="Aprovado")
            expect(t.locator(".item")).to_be_visible()
            t.locator(".item").click()
            t.locator("#id_value").fill("R$ 1.250,00")
            t.locator("#id_method").select_option("Transferência")
            click(t, "Registrar recebimento")
            expect(t.locator(".Recebido")).to_be_visible()
            g.reload()
            expect(g.locator("body")).to_contain_text("Pagamento concluído")
            capture(g, "10-quitacao")
            # Corrige apenas a última parcela, mantendo o pagamento inicial.
            t.get_by_text("Anular lançamento", exact=True).last.click()
            check(t)
            fill(t, "Transferência registrada por engano")
            click(t, "Confirmar anulação")
            expect(t.locator(".receipt").last).to_contain_text("Anulado")
            g.reload()
            expect(g.locator("body")).to_contain_text("1.250,00")
            expect(g.locator("body")).not_to_contain_text("por engano")
            t.locator("#id_method").select_option("Pix")
            click(t, "Registrar recebimento")
            expect(t.locator(".Recebido")).to_be_visible()
            click(t, "Sair")
            fill(t, name, pw)
            click(t, "Entrar")
            t.wait_for_selector(".item")
            check(t)
            capture(t, "11-celular")
            self.assertEqual(errors, [])
            b.close()

    def test_commercial_flow(self):
        import re

        from django.core import mail
        from django.core.cache import cache

        cache.clear()
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path=os.getenv("CHROMIUM"))
            t = b.new_page()
            g = b.new_page(viewport={"width": 375, "height": 810})
            t.set_default_timeout(5000)
            g.set_default_timeout(5000)
            g.on("dialog", lambda dialog: dialog.accept())
            t.goto(self.live_server_url)
            for width in [1440, 960, 820, 780, 375, 320]:
                t.set_viewport_size({"width": width, "height": 900})
                self.assertTrue(
                    t.evaluate("document.body.scrollWidth <= innerWidth"), width
                )
            t.set_viewport_size({"width": 1280, "height": 800})
            logo = t.locator(".brand svg").screenshot()
            sample = t.locator(".scene img").screenshot()
            t.get_by_text("Começar grátis", exact=False).click()
            username = "estudio" + uuid.uuid4().hex[:8]
            password = uuid.uuid4().hex
            t.locator("#id_username").fill(username)
            t.locator("#id_email").fill("estudio@example.org")
            t.locator("#id_password1").fill(password)
            t.locator("#id_password2").fill(password)
            t.get_by_role("button", name="Criar conta").click()
            t.get_by_text("Minha conta").click()
            t.locator("#id_name").fill("Jardim Reformas")
            t.locator("#id_pix_city").fill("Curitiba")
            t.locator("#id_pix_key").fill("teste@example.org")
            t.locator("#id_logo").set_input_files(
                {"name": "logo.png", "mimeType": "image/png", "buffer": logo}
            )
            t.get_by_text("Salvar perfil").click()
            t.locator(".business-logo").evaluate("img=>img.decode()")
            t.get_by_text("Minha assinatura").click()
            expect(t.locator("h1")).to_have_text("Minha assinatura")
            t.locator(".brand").click()
            t.get_by_text("Cadastrar obra →").click()
            for field, value in [
                ("name", "Sobrado"),
                ("client", "Maria"),
                ("base", "12000"),
            ]:
                t.locator("#id_" + field).fill(value)
            t.get_by_text("Salvar obra").click()
            t.get_by_text("＋ Novo adicional").click()
            for field, value in [
                ("title", "Fachada"),
                ("description", "Pintura externa"),
                ("labor", "450"),
                ("materials", "230"),
            ]:
                t.locator("#id_" + field).fill(value)
            t.locator("#id_photos").set_input_files(
                {"name": "exemplo.png", "mimeType": "image/png", "buffer": sample}
            )
            t.get_by_text("Emitir proposta").click()
            g.goto(t.locator("#url").input_value())
            for selector in [".gallery img", ".business-logo"]:
                g.locator(selector).evaluate("img=>img.decode()")
            expect(g.locator("#pix")).to_have_count(0)
            g.locator("#id_signer").fill("Maria")
            g.get_by_text("Aprovar proposta").click()
            g.locator(".pix img").evaluate("img=>img.decode()")
            self.assertIn("5406680.00", g.locator("#pix").input_value())
            self.assertTrue(g.evaluate("document.body.scrollWidth<=innerWidth"))
            if folder := os.getenv("SCREENSHOTS"):
                Path(folder).mkdir(exist_ok=True, parents=True)
                g.screenshot(path=Path(folder) / "12-pix.png", full_page=True)
            t.get_by_text("Sair", exact=True).click()
            t.get_by_text("Esqueci minha senha").click()
            t.locator("#id_email").fill("estudio@example.org")
            t.get_by_text("Enviar link").click()
            expect(t.locator("h1")).to_have_text("Confira seu e-mail")
            url = re.search(
                r"http://\S+/recuperar/nova/\S+", mail.outbox[-1].body
            ).group()
            t.goto(url)
            new = uuid.uuid4().hex
            t.locator("#id_new_password1").fill(new)
            t.locator("#id_new_password2").fill(new)
            t.get_by_text("Salvar senha").click()
            t.get_by_text("Voltar para o login").click()
            t.locator("#id_username").fill(username)
            t.locator("#id_password").fill(new)
            t.get_by_role("button", name="Entrar").click()
            expect(t.locator(".item")).to_contain_text("Fachada")
            b.close()
