/**
 * @file
 * Aviso de la Central de Deudores del BCRA en el formulario de la cotización
 * (`<widget name="cotizador_bcra_alerta"/>`).
 *
 * Cuando el vendedor elige o cambia el cliente, consulta el BCRA en segundo plano
 * (sale.order.cotizador_bcra_alerta) y, si el cliente tiene deudas o cheques rechazados,
 * muestra el aviso arriba de la cotización. El formulario no espera la respuesta. Si la
 * consulta falla no se avisa nada: el detalle está en el botón *Situación BCRA*.
 * Plantilla: bcra_alerta.xml (`cotizador.BcraAlerta`).
 */

import { Component, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { useRecordObserver } from "@web/model/relational_model/utils";
import { standardWidgetProps } from "@web/views/widgets/standard_widget_props";

/**
 * Widget del aviso.
 *
 * Estado (`this.state`): `mensaje`, el texto del aviso ("" = sin aviso).
 */
export class BcraAlerta extends Component {
    static template = "cotizador.BcraAlerta";
    static props = { ...standardWidgetProps };

    /** Inicializa el estado y observa el cliente de la cotización. */
    setup() {
        this.orm = useService("orm");
        this.state = useState({ mensaje: "" });
        this.registro = null;
        this.clienteId = false;
        this.consulta = 0;
        useRecordObserver((record) => this.alCambiarRegistro(record));
    }

    /**
     * Consulta el BCRA si cambió el cliente. Al abrir una cotización guardada no consulta:
     * su cliente es el punto de partida.
     * @param record Registro del formulario (sale.order).
     */
    alCambiarRegistro(record) {
        const clienteId = record.data.partner_id ? record.data.partner_id.id : false;
        if (this.registro !== record.id) {
            this.registro = record.id;
            this.clienteId = record.isNew ? false : clienteId;
            this.state.mensaje = "";
        }
        if (clienteId !== this.clienteId) {
            this.clienteId = clienteId;
            this.consultar(clienteId);
        }
    }

    /**
     * Pide el aviso al servidor sin bloquear el formulario. Una respuesta que llega después de
     * otro cambio de cliente se descarta.
     * @param clienteId Id del cliente elegido, o false si se borró.
     */
    async consultar(clienteId) {
        const consulta = ++this.consulta;
        this.state.mensaje = "";
        if (!clienteId) {
            return;
        }
        let mensaje = false;
        try {
            mensaje = await this.orm.silent.call("sale.order", "cotizador_bcra_alerta", [clienteId]);
        } catch {
            return;
        }
        if (consulta === this.consulta) {
            this.state.mensaje = mensaje || "";
        }
    }
}

registry.category("view_widgets").add("cotizador_bcra_alerta", { component: BcraAlerta });
