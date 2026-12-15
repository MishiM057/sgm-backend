"""Reglas de negocio de Caja (RF-12, RF-13, RF-14).

Sigue el diagrama de estados de la SDD:
(sin turno) -> ABIERTA <-> EN_ARQUEO -> CERRADA, con resultado del arqueo.
"""
import json
from decimal import Decimal

from app.comun.errores import ErrorNegocio
from app.comun.utilidades import ahora
from app.database import transaccion
from app.modulos.caja.modelo import Caja, CierreCaja, MovimientoCaja
from app.modulos.caja.repositorio import (
    CajaRepositorio,
    CierreCajaRepositorio,
    MovimientoCajaRepositorio,
)

CERO = Decimal("0")
MEDIOS = ("EFECTIVO", "TARJETA", "TRANSFERENCIA")


class CajaServicio:
    def __init__(
        self,
        cajas: CajaRepositorio,
        movimientos: MovimientoCajaRepositorio,
        cierres: CierreCajaRepositorio,
    ):
        self.cajas = cajas
        self.movimientos = movimientos
        self.cierres = cierres

    def abrir(self, datos, id_usuario: int) -> Caja:
        with transaccion():
            if self.cajas.activa_de(id_usuario):
                raise ErrorNegocio("Ya tiene un turno de caja activo.")
            return self.cajas.guardar(Caja(id_usuario, ahora(), datos.monto_inicial))

    def actual(self, id_usuario: int) -> Caja:
        caja = self.cajas.activa_de(id_usuario)
        if caja is None:
            raise ErrorNegocio("No hay un turno activo: primero registre la apertura de caja.")
        return caja

    def exigir_abierta(self, id_usuario: int) -> Caja:
        """Condición previa de toda venta (RF-12)."""
        caja = self.actual(id_usuario)
        if caja.estado != "ABIERTA":
            raise ErrorNegocio("La caja está en arqueo: cancele el arqueo o termine el cierre.")
        return caja

    def registrar_movimiento(self, datos, id_usuario: int) -> MovimientoCaja:
        """Ingreso o retiro extraordinario de efectivo, con justificación."""
        with transaccion():
            caja = self.exigir_abierta(id_usuario)
            if datos.tipo == "RETIRO":
                self._exigir_efectivo(caja, datos.monto)
            return self._registrar(caja, id_usuario, datos.tipo, "EFECTIVO", datos.monto, datos.justificacion)

    def registrar_venta(self, caja: Caja, id_venta: int, ingresos: dict[str, Decimal]) -> None:
        """Ingreso de una venta por medio de pago, ya descontado el vuelto. Lo usa Ventas."""
        with transaccion():
            for medio, monto in ingresos.items():
                if monto > 0:
                    self._registrar(caja, caja.id_usuario, "VENTA", medio, monto, f"Venta {id_venta}")

    def registrar_anulacion(
        self, id_caja: int, id_venta: int, devoluciones: dict[str, Decimal], id_usuario: int
    ) -> None:
        """Salida por una venta anulada. Solo mientras el turno de esa venta siga abierto."""
        with transaccion():
            caja = self.cajas.buscar_por_id(id_caja)
            if caja.estado != "ABIERTA":
                raise ErrorNegocio("No se puede anular: el turno de caja de esa venta no está abierto.")
            self._exigir_efectivo(caja, devoluciones.get("EFECTIVO", CERO))
            for medio, monto in devoluciones.items():
                if monto > 0:
                    motivo = f"Anulación de la venta {id_venta}"
                    self._registrar(caja, id_usuario, "ANULACION", medio, monto, motivo)

    def iniciar_arqueo(self, id_usuario: int) -> Caja:
        return self._cambiar_estado(id_usuario, "ABIERTA", "EN_ARQUEO", "La caja ya está en arqueo.")

    def cancelar_arqueo(self, id_usuario: int) -> Caja:
        return self._cambiar_estado(id_usuario, "EN_ARQUEO", "ABIERTA", "La caja no está en arqueo.")

    def cerrar(self, datos, id_usuario: int) -> CierreCaja:
        """Compara lo contado con lo esperado, guarda la diferencia y cierra el turno."""
        with transaccion():
            caja = self.actual(id_usuario)
            if caja.estado != "EN_ARQUEO":
                raise ErrorNegocio("Primero debe iniciar el arqueo de la caja.")
            esperado = self.saldos(caja)
            efectivo = sum((c.denominacion * c.cantidad for c in datos.efectivo), CERO)
            contado = efectivo + datos.total_tarjeta + datos.total_transferencia
            diferencia = contado - sum(esperado.values())
            if diferencia == 0:
                resultado = "CUADRADO"
            else:
                resultado = "SOBRANTE" if diferencia > 0 else "FALTANTE"

            cierre = self.cierres.guardar(
                CierreCaja(
                    id_caja=caja.id_caja,
                    id_usuario=id_usuario,
                    fecha_cierre=ahora(),
                    conteo_efectivo=json.dumps([c.model_dump(mode="json") for c in datos.efectivo]),
                    efectivo_contado=efectivo,
                    tarjeta_contado=datos.total_tarjeta,
                    transferencia_contado=datos.total_transferencia,
                    efectivo_esperado=esperado["EFECTIVO"],
                    tarjeta_esperado=esperado["TARJETA"],
                    transferencia_esperado=esperado["TRANSFERENCIA"],
                    total_contado=contado,
                    diferencia=diferencia,
                    resultado=resultado,
                )
            )
            caja.estado = "CERRADA"
            self.cajas.guardar(caja)
            return cierre

    def saldos(self, caja: Caja) -> dict[str, Decimal]:
        """Saldo esperado por medio de pago. El fondo inicial cuenta como efectivo."""
        saldos = dict.fromkeys(MEDIOS, CERO)
        saldos["EFECTIVO"] = caja.monto_inicial
        for movimiento in self.movimientos.listar(id_caja=caja.id_caja):
            saldos[movimiento.medio] += movimiento.efecto
        return saldos

    def _exigir_efectivo(self, caja: Caja, monto: Decimal) -> None:
        if monto > self.saldos(caja)["EFECTIVO"]:
            raise ErrorNegocio("No hay suficiente efectivo en la caja.", "monto")

    def _registrar(self, caja, id_usuario, tipo, medio, monto, justificacion) -> MovimientoCaja:
        return self.movimientos.guardar(
            MovimientoCaja(caja.id_caja, id_usuario, ahora(), tipo, medio, monto, justificacion)
        )

    def _cambiar_estado(self, id_usuario: int, desde: str, hacia: str, mensaje: str) -> Caja:
        with transaccion():
            caja = self.actual(id_usuario)
            if caja.estado != desde:
                raise ErrorNegocio(mensaje)
            caja.estado = hacia
            return self.cajas.guardar(caja)


caja_servicio = CajaServicio(CajaRepositorio(), MovimientoCajaRepositorio(), CierreCajaRepositorio())
