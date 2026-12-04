/**
 * @file
 * Tours de navegador del módulo (los corre tests/test_tours.py).
 *
 * - `cotizador_configurator_tour`: en una cotización abre el configurador, elige la máquina y
 *   sus atributos, cambia la opción de un grupo de opción única, comprueba que una opción que
 *   está en una exclusión se bloquea con la cuchilla (y al revés) y confirma.
 * - `cotizador_editar_tour`: en una cotización que ya tiene una máquina, *Configurar* la abre para
 *   editarla con sus accesorios marcados; se cambia una opción y se guarda.
 * - `cotizador_bcra_alerta_tour`: en una cotización cambia el cliente y espera el aviso del BCRA,
 *   que llega en segundo plano.
 * - `cotizador_website_quote_tour`: en la ficha de la máquina completa los pasos del configurador
 *   de la tienda y envía *Solicitar Cotización* como visitante.
 */

import { registry } from "@web/core/registry";

// Configurador visual: el estándar del grupo de opción única arranca elegido, elegir una
// alternativa lo reemplaza y la cotización queda con las secciones del cotizador.
registry.category("web_tour.tours").add("cotizador_configurator_tour", {
    steps: () => [
        { trigger: ".o_form_view button[name='action_open_config_wizard']", run: "click" },
        { trigger: ".model-card:contains('Pionera')", run: "click" },
        { trigger: ".tree-branch-pill:contains('16 Lineas')", run: "click" },
        { trigger: "button:contains('Paso Siguiente: Accesorios')", run: "click" },
        { trigger: ".o_cotizador_choice_option:contains('Kit Fino') input:checked" },
        { trigger: ".o_cotizador_choice_option:contains('Kit Grueso'):contains('+ USD')" },
        { trigger: ".o_cotizador_choice_option:contains('Kit Grueso') input", run: "click" },
        { trigger: ".o_cotizador_choice_option:contains('Kit Fino') input:not(:checked)" },
        { trigger: ".o_cotizador_choice_option:contains('Kit Grueso') input:checked" },
        // Kit Mixto (opción única) también está en la exclusión "Cuchillas": se bloquean entre sí
        { trigger: ".accessory-card:contains('Cuchilla A') input[type='checkbox']", run: "click" },
        { trigger: ".o_cotizador_choice_option:contains('Kit Mixto') input:disabled" },
        { trigger: ".o_cotizador_choice_option:contains('Kit Mixto'):contains('Cuchillas')" },
        { trigger: ".accessory-card:contains('Cuchilla A') input[type='checkbox']", run: "click" },
        { trigger: ".o_cotizador_choice_option:contains('Kit Mixto') input:enabled", run: "click" },
        { trigger: ".accessory-card:contains('Cuchilla A') input[type='checkbox']:disabled" },
        { trigger: ".o_cotizador_choice_option:contains('Kit Grueso') input", run: "click" },
        { trigger: ".accessory-card:contains('Cuchilla A') input[type='checkbox']:enabled" },
        { trigger: ".cotizador-summary-panel button:contains('Añadir a la Cotización'):enabled", run: "click" },
        { trigger: ".o_section_and_note_list_view tr.o_is_line_section:nth-child(1)" },
        { trigger: ".o_field_product_label_section_and_note_cell:contains('Kit Grueso')" },
    ],
});

// Editar una máquina ya configurada (issue #32): abre en accesorios con lo cotizado y la reemplaza.
registry.category("web_tour.tours").add("cotizador_editar_tour", {
    steps: () => [
        { trigger: ".o_form_view button[name='action_open_config_wizard']", run: "click" },
        { trigger: ".o_cotizador_editando:contains('Pionera')" },
        { trigger: ".o_cotizador_choice_option:contains('Kit Grueso') input:checked" },
        { trigger: ".o_cotizador_choice_option:contains('Kit Mixto') input:enabled", run: "click" },
        { trigger: ".cotizador-summary-panel button:contains('Guardar Cambios'):enabled", run: "click" },
        { trigger: ".o_field_product_label_section_and_note_cell:contains('Kit Mixto')" },
    ],
});

// Aviso del BCRA: al cambiar el cliente aparece arriba de la cotización sin bloquear el formulario.
registry.category("web_tour.tours").add("cotizador_bcra_alerta_tour", {
    steps: () => [
        { trigger: ".o_form_view:not(:has(.o_cotizador_bcra_alerta))" },
        { trigger: ".o_field_widget[name='partner_id'] input", run: "edit Deudor Tour" },
        { trigger: ".o_field_widget[name='partner_id'] .dropdown-item:contains('Deudor Tour')", run: "click" },
        { trigger: ".o_cotizador_bcra_alerta:contains('deuda total')" },
        { trigger: ".o_form_button_save", run: "click" },
        { trigger: ".o_form_saved .o_cotizador_bcra_alerta" },
    ],
});

// Tienda: configurar la máquina paso a paso y solicitar cotización como visitante anónimo.
// La página de confirmación solo aparece si el JS cargó el token firmado del formulario.
registry.category("web_tour.tours").add("cotizador_website_quote_tour", {
    steps: () => [
        { trigger: ".cotizador-option-card:contains('16 Lineas')", run: "click" },
        { trigger: ".cotizador-option-card:contains('52 cm')", run: "click" },
        { trigger: "#btn_solicitar_cotizacion:enabled", run: "click" },
        { trigger: "#modal_solicitar_cotizacion input[name='contact_name']", run: "edit Visitante Tour" },
        { trigger: "#modal_solicitar_cotizacion input[name='email']", run: "edit tour@example.com" },
        { trigger: "#modal_solicitar_cotizacion input[name='phone']", run: "edit 3415551234" },
        { trigger: "#modal_solicitar_cotizacion button[type='submit']", run: "click", expectUnloadPage: true },
        { trigger: "h1:contains('Solicitud de cotización recibida')" },
    ],
});
