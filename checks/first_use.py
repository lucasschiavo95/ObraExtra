"""Primeiro acesso com uma conta criada pela interface móvel."""

import re
import uuid

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from playwright.sync_api import expect, sync_playwright

from .browser_support import launch, snapshot


class FirstVisit(StaticLiveServerTestCase):
    def test_mobile_first_visit(self):
        """Conta sem obras e sem perfil, do cadastro até o primeiro recebimento."""
        from django.core import mail

        with sync_playwright() as playwright:
            browser = launch(playwright)
            mobile = dict(
                viewport={"width": 360, "height": 760},
                locale="pt-BR",
                has_touch=True,
                is_mobile=True,
            )
            owner = browser.new_page(**mobile)
            guest = browser.new_page(**mobile)
            errors = []
            for page in (owner, guest):
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.on("dialog", lambda dialog: dialog.accept())
                page.set_default_timeout(6000)

            def step(page, name):
                self.assertLessEqual(
                    page.evaluate("document.documentElement.scrollWidth"), 360
                )
                snapshot(page, name, folder="primeiro-acesso")

            owner.goto(self.live_server_url)
            owner.get_by_text("Começar grátis", exact=False).tap()
            expect(owner.locator("#id_password1")).to_be_visible()
            step(owner, "01-cadastro")
            owner.locator("#id_username").fill("joao.reformas")
            owner.locator("#id_email").fill("joao@example.org")
            password = uuid.uuid4().hex
            owner.locator("#id_password1").fill(password)
            owner.locator("#id_password2").fill(password)
            owner.get_by_role("button", name="Mostrar senha").tap()
            expect(owner.locator("#id_password2")).to_have_attribute("type", "text")
            owner.get_by_role("button", name="Ocultar senha").tap()
            expect(owner.locator("#id_password1")).to_have_attribute("type", "password")
            owner.get_by_role("button", name="Criar conta").tap()
            verify = owner.get_by_role("link", name="Verificar e-mail")
            expect(verify).to_be_visible()
            step(owner, "02-boas-vindas")
            verify.tap()
            code = re.search(r"confirmação: (\d{6})", mail.outbox[-1].body).group(1)
            owner.locator("#code").fill(code)
            owner.get_by_role("button", name="Confirmar e-mail").tap()
            expect(owner.get_by_role("status")).to_contain_text("E-mail verificado")
            owner.get_by_text("Cadastrar obra →").tap()
            owner.locator("#id_name").fill("Casa Azul")
            owner.locator("#id_client").fill("Maria Lima")
            owner.locator("#id_base").fill("13.000,00")
            owner.get_by_text("Salvar obra").tap()
            expect(owner.locator(".first-extra")).to_be_visible()
            expect(owner.locator(".stats")).to_have_count(0)
            step(owner, "03-obra")
            owner.get_by_text("＋ Novo adicional").tap()
            owner.locator("#model").select_option(label="Pintura")
            expect(owner.locator("#id_title")).to_have_value("Pintura de parede")
            owner.locator("#scope summary").tap()
            owner.locator("#id_labor").fill("850")
            owner.locator("#id_materials").fill("0")
            owner.locator("#id_business_name").fill("João Reformas")
            expect(owner.locator("#sum")).to_contain_text("850,00")
            step(owner, "04-proposta")
            owner.get_by_text("Emitir proposta").tap()
            link = owner.locator("#url").input_value()
            owner.get_by_role("link", name="Visualizar").tap()
            expect(owner.locator("#id_signer")).to_be_disabled()
            expect(owner.locator(".issuer")).to_contain_text("João Reformas")
            step(owner, "05-previa")
            owner.get_by_text("← Voltar à proposta").tap()
            expect(owner.locator("#url")).to_have_value(link)

            guest.goto(link)
            expect(guest.locator("#id_signer")).to_be_enabled()
            guest.locator("#id_signer").fill("Maria Lima")
            guest.get_by_role("button", name="Aprovar sem alterações").tap()
            expect(guest.locator(".Aprovado")).to_be_visible()
            step(guest, "06-aprovada")
            owner.reload()
            owner.locator("#id_method").select_option("Pix")
            owner.locator("#id_value").fill("350,00")
            owner.get_by_role("button", name="Registrar recebimento").tap()
            expect(owner.locator(".balance")).to_contain_text("500,00")
            guest.reload()
            expect(guest.locator(".balance")).to_contain_text("500,00")
            step(guest, "07-saldo")
            owner.locator(".brand").tap()
            expect(owner.locator(".stats")).to_contain_text("500,00")
            step(owner, "08-painel")
            self.assertEqual(errors, [])
            browser.close()
