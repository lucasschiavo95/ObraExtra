import os
import re
import uuid
from pathlib import Path

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from playwright.sync_api import expect, sync_playwright

from .contrast import contrast


def launch(playwright):
    if os.getenv("LAYOUT_BROWSER") == "webkit":
        return playwright.webkit.launch()
    return playwright.chromium.launch(executable_path=os.getenv("CHROMIUM"))


class BrowserWorkflow(StaticLiveServerTestCase):
    def test_proposal_flow(self):
        with sync_playwright() as p:
            b = launch(p)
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
            expect(t.locator("#labor-preview")).to_contain_text("500,00")
            expect(t.locator("#materials-preview")).to_contain_text("850,25")
            self.assertGreaterEqual(contrast(t.locator("#sum b")), 4.5)
            capture(t, "03-adicional")
            click(t, "Emitir proposta")
            t.wait_for_selector("#url")
            capture(t, "04-link")
            t.locator("#copy").click()
            expect(t.locator("#copy-feedback")).to_have_text(
                re.compile("Link copiado|Copie o texto selecionado")
            )
            expect(t.locator("#copy")).to_have_text("Copiar link")
            g.goto(t.locator("#url").input_value())
            check(g)
            expect(g.locator(".issuer")).to_contain_text("Jardim Reformas")
            fill(g, "Carla Mendes")
            capture(g, "05-cliente")
            g.get_by_role("button", name="Aprovar sem alterações").click()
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
            if b.browser_type.name == "chromium":
                self.assertGreater(len(t.pdf()), 1000)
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
            click(t, "Menu")
            click(t, "Sair")
            fill(t, name, pw)
            click(t, "Entrar")
            t.wait_for_selector(".item")
            check(t)
            capture(t, "11-celular")
            self.assertEqual(errors, [])
            b.close()

    def test_commercial_flow(self):
        from django.core import mail
        from django.core.cache import cache

        cache.clear()
        with sync_playwright() as p:
            b = launch(p)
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
            t.get_by_role("link", name="Minha conta").click()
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
            g.locator('a[href="#resposta"]').click()
            expect(g.locator("#resposta")).to_be_focused()
            g.locator("#id_signer").fill("Maria")
            g.get_by_role("button", name="Aprovar sem alterações").click()
            g.locator(".pix img").evaluate("img=>img.decode()")
            g.locator('a[href="#pagar"]').click()
            expect(g.locator("#pagar")).to_be_focused()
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

    def test_demo(self):
        from obras.models import Job, Proposal

        with sync_playwright() as p:
            browser = launch(p)
            page = browser.new_page(viewport={"width": 1280, "height": 860})
            page.set_default_timeout(4000)
            page.goto(self.live_server_url)
            page.get_by_text("Testar sem cadastro").click()
            demo = page.locator("#demo")
            page.locator("#quote button").click()
            page.locator("#review").click()
            expect(page.locator("#demo-state")).to_have_text("Revisão solicitada")
            expect(page.locator("#quote h3")).to_be_focused()
            page.locator("#work").fill("R$ 1.200,25")
            page.locator("#supplies").fill("50,25")
            page.locator("#quote button").click()
            expect(page.locator("#quote-total")).to_contain_text("1.250,50")
            expect(page.locator("#client-view h3")).to_be_focused()
            if folder := os.getenv("SCREENSHOTS"):
                Path(folder).mkdir(exist_ok=True, parents=True)
                demo.screenshot(path=Path(folder) / "13-demo.png")
            page.locator("#approve").click()
            expect(page.locator("#receive h3")).to_be_focused()
            expect(page.locator("#outstanding")).to_contain_text("1.250,50")
            page.set_viewport_size({"width": 375, "height": 844})
            page.locator("#receive button").click()
            expect(page.locator("#outstanding")).to_contain_text("625,25")
            if folder:
                demo.screenshot(path=Path(folder) / "14-demo-celular.png")
            self.assertTrue(page.evaluate("document.body.scrollWidth<=innerWidth"))
            page.locator("#receive button").click()
            expect(page.locator("#finished")).to_be_visible()
            page.locator("#restart").click()
            expect(page.locator("#quote")).to_be_visible()
            for route in ["/privacidade/", "/termos/"]:
                page.goto(self.live_server_url + route)
                expect(page.locator("h1")).to_be_visible()
            browser.close()
        self.assertFalse(Job.objects.exists() or Proposal.objects.exists())

    def test_change_and_refund(self):
        from django.contrib.auth.models import User
        from django.core import mail

        from obras.models import EmailVerification, Job

        user = User.objects.create_user(
            "clara", email="clara@example.org", password="Nova-senha!234"
        )
        EmailVerification.objects.create(owner=user, address=user.email)
        job = Job.objects.create(
            owner=user, name="Casa Jardim", client="Maria", base=15000
        )
        with sync_playwright() as p:
            browser = launch(p)
            owner = browser.new_page(viewport={"width": 390, "height": 810})
            guest = browser.new_page(viewport={"width": 360, "height": 810})
            for page in (owner, guest):
                page.set_default_timeout(5000)
                page.on("dialog", lambda d: d.accept())
            owner.goto(self.live_server_url + "/entrar/")
            owner.locator("#id_username").fill("clara")
            owner.locator("#id_password").fill("Nova-senha!234")
            owner.get_by_role("button", name="Entrar").click()
            owner.wait_for_selector("#jobs")
            owner.goto(self.live_server_url + f"/obra/{job.pk}/novo/")
            owner.locator("#model").select_option(label="Pintura")
            expect(owner.locator("#id_title")).to_have_value("Pintura de parede")
            owner.locator("#id_labor").fill("350")
            owner.locator("#id_materials").fill("150")
            owner.get_by_text("Validade e parcelamento").click()
            owner.locator("#id_first_due").fill("2025-03-31")
            owner.locator("#id_parts").fill("2")
            owner.get_by_text("Exigir código por e-mail").click()
            owner.locator("#id_client_email").fill("maria@example.org")
            owner.get_by_text("Emitir proposta").click()
            guest.goto(owner.locator("#url").input_value())

            def enter_code():
                guest.get_by_role("button", name="Enviar código por e-mail").click()
                expect(guest.locator("[role=status]")).to_contain_text("Código enviado")
                guest.locator("#id_signer").fill("Maria")
                guest.locator("#id_code").fill(
                    re.search(r"confirmação: (\d{6})", mail.outbox[-1].body).group(1)
                )

            enter_code()
            guest.get_by_role("button", name="Aprovar sem alterações").click()
            with guest.expect_download() as download:
                guest.get_by_text("↓ Baixar comprovante", exact=False).click()
            self.assertIn("500,00", download.value.path().read_text())
            owner.reload()
            owner.locator("#id_method").select_option("Pix")
            owner.locator("#id_value").fill("300")
            owner.get_by_text("Registrar recebimento").click()
            owner.get_by_text("Propor redução", exact=False).click()
            owner.locator("#id_value").fill("200")
            owner.locator("#id_reason").fill("Apenas a parede da sala será pintada.")
            owner.get_by_text("Propor ajuste ao cliente").click()
            owner.wait_for_selector("#url")
            guest.reload()
            expect(
                guest.get_by_text("Aceitar ajuste para", exact=False)
            ).to_be_visible()
            if folder := os.getenv("SCREENSHOTS"):
                Path(folder).mkdir(exist_ok=True, parents=True)
                guest.screenshot(path=Path(folder) / "15-ajuste.png", full_page=True)
            enter_code()
            guest.get_by_text("Aceitar ajuste para", exact=False).click()
            expect(guest.locator(".warning")).to_contain_text("100,00")
            owner.reload()
            owner.get_by_text("Registrar devolução de", exact=False).click()
            expect(owner.locator(".Recebido")).to_be_visible()
            guest.reload()
            expect(guest.locator("body")).to_contain_text("Devolução registrada")
            if folder:
                guest.screenshot(path=Path(folder) / "16-devolucao.png", full_page=True)
            for page in (guest, owner):
                self.assertTrue(page.evaluate("document.body.scrollWidth<=innerWidth"))
            browser.close()

    def test_responsive_layout(self):
        """Valida telas estreitas, transições do menu e dados no limite de tamanho."""
        from django.contrib.auth.models import User

        from obras.models import BusinessProfile, Job, Proposal

        password = uuid.uuid4().hex
        user = User.objects.create_user("jardim", password=password)
        BusinessProfile.objects.create(owner=user, name="Jardim Reformas")
        job = Job.objects.create(
            owner=user, name="Casa Jardim", client="Maria Silva", base=28000
        )
        for title, status, labor, materials in [
            ("Pintura da fachada", "Recusado", 1200, 420),
            ("Instalação de tomadas", "Aprovado", 690, 160),
            ("Revestimento da suíte", "Pendente", 500, 850),
        ]:
            proposal = Proposal.objects.create(
                job=job,
                title=title,
                description="Serviço adicional",
                labor=labor,
                materials=materials,
                status=status,
            )
        long_job = Job.objects.create(
            owner=user,
            name="J" * 100,
            client="C" * 100,
            base="9999999999.99",
            archived=True,
        )
        long_item = Proposal.objects.create(
            job=long_job,
            title="S" * 120,
            description="X" * 700,
            labor="9999999999.99",
            materials="9999999999.99",
            status="Aprovado",
        )

        with sync_playwright() as p:
            b = launch(p)
            page = b.new_page(has_touch=True, locale="pt-BR", is_mobile=True)
            page.set_default_timeout(5000)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))

            def inspect(route, name=None, expand=False):
                page.goto(self.live_server_url + route)
                page.evaluate("document.fonts.ready")
                if expand:
                    page.locator(".sheet details").evaluate_all(
                        "nodes=>nodes.forEach(n=>n.open=true)"
                    )
                for width in [320, 360, 390, 540, 768, 820, 881, 1024, 1440]:
                    page.set_viewport_size({"width": width, "height": 880})
                    with self.subTest(route=route, width=width):
                        self.assertLessEqual(
                            page.evaluate("document.documentElement.scrollWidth"), width
                        )
                        clipped = page.evaluate("""() => Array.from(document.querySelectorAll(
                            'main button, nav a, main .button, .sheet, .panel, .item, .stats, .pill, .cost, .sample, summary, h1, h2, .trial>div, .installment'
                        )).filter(node => node.clientWidth && node.scrollWidth>node.clientWidth+1)
                        .map(node => node.tagName + '.' + node.className)""")
                        self.assertEqual(clipped, [])
                    if (
                        name
                        and width in [390, 768, 1440]
                        and (folder := os.getenv("SCREENSHOTS"))
                    ):
                        target = Path(folder) / "responsivo"
                        target.mkdir(parents=True, exist_ok=True)
                        page.screenshot(
                            path=target / f"{name}-{width}.png",
                            full_page=True,
                            mask=[page.locator("#url")],
                        )

            inspect("/", "inicio")
            page.set_viewport_size({"width": 320, "height": 640})
            menu = page.locator("#menu")
            menu.tap()
            page.locator('#links a[href="#planos"]').tap()
            expect(menu).to_have_attribute("aria-expanded", "false")
            inspect("/cadastro/")
            inspect("/recuperar/")
            inspect("/entrar/")
            self.assertGreaterEqual(contrast(page.locator(".auth button")), 4.5)
            self.assertGreaterEqual(contrast(page.locator(".auth label").first), 4.5)
            field = page.locator("#id_username")
            self.assertGreaterEqual(contrast(field, "borderTopColor"), 3)
            page.locator(".brand").focus()
            page.keyboard.press("Tab")
            expect(field).to_be_focused()
            expect(field).to_have_css("outline-style", "solid")
            self.assertGreaterEqual(contrast(field, "outlineColor"), 3)
            page.locator("#id_username").fill(user.username)
            page.locator("#id_password").fill(password)
            page.get_by_role("button", name="Entrar").click()
            page.wait_for_selector("#jobs")
            inspect("/", "painel")
            for pill in page.locator(".item .pill").all():
                self.assertGreaterEqual(contrast(pill), 4.5, pill.inner_text())
            page.set_viewport_size({"width": 360, "height": 640})
            menu.tap()
            expect(page.locator("#links")).to_be_visible()
            page.keyboard.press("Escape")
            expect(menu).to_be_focused()
            expect(page.locator("#links")).to_be_hidden()
            page.locator("#choose").tap()
            expect(page.locator("dialog")).to_be_visible()
            page.locator(".pick").first.tap()
            expect(page.locator("#id_title")).to_be_visible()
            expect(page.locator(".errorlist")).to_have_count(0)
            page.locator("#model").select_option(label="Elétrica")
            expect(page.locator("#id_title")).to_have_value("Novo ponto de tomada")
            page.locator("#id_labor").fill("0")
            page.locator("#id_materials").fill("0")
            page.get_by_role("button", name="Emitir proposta").tap()
            expect(page.locator(".errorlist").first).to_be_focused()
            inspect(f"/obra/{job.pk}/novo/", "novo", expand=True)
            inspect(f"/obra/{job.pk}/revisar/{proposal.pk}/")
            expect(page.locator("#id_title")).to_have_value(proposal.title)
            expect(page.locator(".errorlist")).to_have_count(0)
            inspect("/conta/")
            expect(page.locator("#id_name")).to_have_value("Jardim Reformas")
            expect(page.locator(".errorlist")).to_have_count(0)
            inspect("/planos/")
            inspect("/nova/")
            inspect(f"/obra/{long_job.pk}/")
            inspect(f"/adicional/{long_item.pk}/", expand=True)
            inspect(f"/p/{long_item.token}/")
            inspect(f"/p/{proposal.token}/", "cliente", expand=True)
            self.assertEqual(errors, [])
            b.close()

    def test_filters_and_keyboard_navigation(self):
        from datetime import timedelta

        from django.contrib.auth.models import User
        from django.utils import timezone

        from obras.models import Adjustment, Job, Proposal

        user = User.objects.create_user("cliente", password=uuid.uuid4().hex)
        job = Job.objects.create(owner=user, name="Sala", client="João", base=2000)
        values = dict(
            job=job, labor=500, materials=100, status=Proposal.Status.APPROVED
        )
        Proposal.objects.create(
            **values,
            title="Elétrica",
            first_due=timezone.localdate() - timedelta(days=1),
        )
        proposal = Proposal.objects.create(**values, title="Pintura")
        Adjustment.objects.create(
            proposal=proposal, original=600, value=500, reason="Menor área"
        )
        self.client.force_login(user)
        with sync_playwright() as playwright:
            browser = launch(playwright)
            page = browser.new_page(viewport={"width": 360, "height": 760})
            page.context.add_cookies(
                [
                    {
                        "name": "sessionid",
                        "value": self.client.cookies["sessionid"].value,
                        "url": self.live_server_url,
                    }
                ]
            )
            page.goto(self.live_server_url)
            page.set_default_timeout(5000)
            page.keyboard.press("Tab")
            expect(page.locator(".skip")).to_be_focused()
            page.keyboard.press("Enter")
            expect(page.locator("main")).to_be_focused()
            search = page.locator("#search")
            state = page.locator("#filter")
            result = page.locator(".item:visible")
            state.select_option(label="Em atraso")
            expect(result).to_contain_text("Elétrica")
            expect(page.locator("#result-count")).to_have_text("1 de 2 adicionais")
            search.fill("pintura")
            expect(page.locator("#empty")).to_be_visible()
            state.select_option(label="Ajuste pendente")
            expect(result).to_contain_text("Pintura")
            page.locator("#reset").press("Enter")
            expect(search).to_be_focused()
            expect(result).to_have_count(2)
            expect(state).to_have_value("")
            search.fill("eletrica")
            expect(result).to_contain_text("Elétrica")
            page.locator("#choose").press("Enter")
            expect(page.locator("dialog")).to_be_visible()
            page.keyboard.press("Escape")
            expect(page.locator("#choose")).to_be_focused()
            browser.close()
