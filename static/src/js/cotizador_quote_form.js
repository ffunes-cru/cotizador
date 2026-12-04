/**
 * @file
 * Formulario *Solicitar Cotización* de la tienda: completa el token anti-bots (y lo renueva si la
 * página lleva más de una hora abierta) y la variante elegida.
 *
 * Al cargar la página pide a `/cotizador/form_token` la hora de apertura firmada y la guarda en
 * el campo oculto `cotizador_form_token`. El servidor rechaza envíos sin token, con token
 * vencido o enviados más rápido de lo que tarda una persona
 * (controllers/main.py, CotizadorWebsiteController._check_form_token).
 */

import { Interaction } from "@web/public/interaction";
import { registry } from "@web/core/registry";
import { rpc } from "@web/core/network/rpc";

/** Antigüedad del token (ms) a partir de la cual se renueva al abrir el formulario. */
const TOKEN_RENEW_MS = 60 * 60 * 1000;

/** Interacción del sitio web sobre `form[data-cotizador-quote-form]`. */
export class CotizadorQuoteForm extends Interaction {
    static selector = "form[data-cotizador-quote-form]";

    /**
     * Pide el token firmado antes de activar el formulario.
     * @returns {Promise<void>}
     */
    async willStart() {
        await this.pedirToken();
    }

    dynamicContent = { _root: { "t-on-submit": this.alEnviar } };

    /** Copia el token al campo oculto y lo renueva si el formulario se abre mucho después. */
    start() {
        this.ponerToken();
        const modal = this.el.closest(".modal");
        if (modal) {
            this.addListener(modal, "show.bs.modal", this.alAbrir);
        }
    }

    /**
     * Pide un token firmado nuevo.
     * @returns {Promise<void>}
     */
    async pedirToken() {
        this.token = await this.waitFor(rpc("/cotizador/form_token"));
        this.tokenPedido = Date.now();
    }

    /** Copia el token al campo oculto del formulario. */
    ponerToken() {
        this.el.querySelector("input[name='cotizador_form_token']").value = this.token;
    }

    /**
     * Al abrir el formulario: el token vence a las 2 h, así que con la página abierta más de una
     * hora se pide otro (si no, el envío se rechazaría y se perdería lo escrito). No se renueva
     * siempre: el servidor también rechaza los envíos hechos a segundos de pedir el token.
     * @returns {Promise<void>}
     */
    async alAbrir() {
        if (Date.now() - this.tokenPedido > TOKEN_RENEW_MS) {
            await this.pedirToken();
            this.ponerToken();
        }
    }

    /**
     * Al enviar, toma la variante elegida en la ficha. Odoo actualiza el `product_id` de la ficha
     * (`.js_product`) al cambiar de variante, pero el formulario está fuera de ese bloque.
     */
    alEnviar() {
        const variante = document.querySelector(".js_product input.product_id");
        if (variante && variante.value) {
            this.el.querySelector("input[name='product_id']").value = variante.value;
        }
    }
}

registry.category("public.interactions").add("cotizador.quote_form", CotizadorQuoteForm);
