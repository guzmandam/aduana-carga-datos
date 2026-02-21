-- Generated from db/schemas/registry.json
begin;

create table if not exists asc_501 (
  "Patente" text not null,
  "Pedimento" text not null,
  "SeccionAduanera" text not null,
  "TipoOperacion" text not null,
  "ClaveDocumento" text not null,
  "SeccionAduaneraEntrada" text,
  "CurpContribuyente" text,
  "Rfc" text not null,
  "CurpAgenteA" text,
  "TipoCambio" numeric(9,5) not null,
  "TotalFletes" numeric(12,0),
  "TotalSeguros" numeric(12,0),
  "TotalEmbalajes" numeric(12,0),
  "TotalIncrementables" numeric(12,0),
  "TotalDeducibles" numeric(12,0),
  "PesoBrutoMercancia" numeric(14,3) not null,
  "MedioTransporteSalida" bigint,
  "MedioTransporteArribo" bigint,
  "MedioTransporteEntrada_Salida" bigint,
  "DestinoMercancia" bigint not null,
  "NombreContribuyente" text not null,
  "CalleContribuyente" text not null,
  "NumInteriorContribuyente" text,
  "NumExteriorContribuyente" text,
  "CPContribuyente" text not null,
  "MunicipioContribuyente" text not null,
  "EntidadFedContribuyente" text,
  "PaisContribuyente" text not null,
  "TipoPedimento" bigint not null,
  "FechaRecepcionPedimento" timestamp without time zone not null,
  "FechaPagoReal" timestamp without time zone not null,
  constraint pk_asc_501 primary key ("Patente", "Pedimento", "SeccionAduanera")
);

create table if not exists asc_502 (
  "Patente" text not null,
  "Pedimento" text not null,
  "SeccionAduanera" text not null,
  "RfcTransportista" text not null,
  "CurpTransportista" text,
  "NombreTransportista" text not null,
  "PaisTransporte" text not null,
  "IdentificadorTransporte" text,
  "FechaPagoReal" timestamp without time zone not null,
  constraint pk_asc_502 primary key ("Patente", "Pedimento", "SeccionAduanera", "RfcTransportista")
);

create table if not exists asc_503 (
  "Patente" text not null,
  "Pedimento" text not null,
  "SeccionAduanera" text not null,
  "NumeroGuia" text not null,
  "TipoGuia" text not null,
  "FechaPagoReal" timestamp without time zone not null,
  constraint pk_asc_503 primary key ("Patente", "Pedimento", "SeccionAduanera", "NumeroGuia")
);

create table if not exists asc_504 (
  "Patente" text not null,
  "Pedimento" text not null,
  "SeccionAduanera" text not null,
  "NumContenedor" text not null,
  "TipoContenedor" bigint not null,
  "FechaPagoReal" timestamp without time zone not null,
  constraint pk_asc_504 primary key ("Patente", "Pedimento", "SeccionAduanera", "NumContenedor")
);

create table if not exists asc_505 (
  "Patente" text not null,
  "Pedimento" text not null,
  "SeccionAduanera" text not null,
  "FechaFacturacion" date not null,
  "NumeroFactura" text not null,
  "TerminoFacturacion" text,
  "MonedaFacturacion" text,
  "ValorDolares" numeric(14,2),
  "ValorMonedaExtranjera" numeric(14,2),
  "PaisFacturacion" text,
  "EntidadFedFacturacion" text,
  "IndentFiscalProveedor" text,
  "ProveedorMercancia" text,
  "CalleProveedor" text,
  "NumInteriorProveedor" text,
  "NumExteriorProveedor" text,
  "CpProveedor" text,
  "MunicipioProveedor" text,
  "FechaPagoReal" timestamp without time zone not null,
  constraint pk_asc_505 primary key ("Patente", "Pedimento", "SeccionAduanera", "NumeroFactura")
);

create table if not exists asc_506 (
  "Patente" text not null,
  "Pedimento" text not null,
  "SeccionAduanera" text not null,
  "TipoFecha" bigint not null,
  "FechaOperacion" date not null,
  "FechaValidacionPagoR" timestamp without time zone not null,
  constraint pk_asc_506 primary key ("Patente", "Pedimento", "SeccionAduanera", "TipoFecha")
);

create table if not exists asc_507 (
  "Patente" text not null,
  "Pedimento" text not null,
  "SeccionAduanera" text not null,
  "ClaveCaso" text not null,
  "IdentificadorCaso" text,
  "TipoPedimento" bigint not null,
  "ComplementoCaso" text,
  "FechaValidacionPagoR" timestamp without time zone not null,
  constraint pk_asc_507 primary key ("Patente", "Pedimento", "SeccionAduanera", "ClaveCaso", "IdentificadorCaso")
);

create table if not exists asc_508 (
  "Patente" text not null,
  "Pedimento" text not null,
  "SeccionAduanera" text not null,
  "InstitucionEmisora" bigint not null,
  "NumeroCuenta" bigint not null,
  "FolioConstancia" text not null,
  "FechaConstancia" date not null,
  "TipoCuenta" bigint not null,
  "ClaveGarantia" bigint not null,
  "ValorUnitarioTitulo" numeric(14,4),
  "TotalGarantia" numeric(14,2) not null,
  "CantidadUnidades" numeric(14,4),
  "TitulosAsignados" numeric(11,4),
  "FechaPagoReal" timestamp without time zone not null,
  constraint pk_asc_508 primary key ("Patente", "Pedimento", "SeccionAduanera", "NumeroCuenta", "FolioConstancia")
);

create table if not exists asc_509 (
  "Patente" text not null,
  "Pedimento" text not null,
  "SeccionAduanera" text not null,
  "ClaveContribucion" bigint not null,
  "TasaContribucion" numeric(10,5) not null,
  "TipoTasa" bigint not null,
  "TipoPedimento" bigint not null,
  "FechaPagoReal" timestamp without time zone not null,
  constraint pk_asc_509 primary key ("Patente", "Pedimento", "SeccionAduanera", "ClaveContribucion", "TipoPedimento")
);

create table if not exists asc_510 (
  "Patente" text not null,
  "Pedimento" text not null,
  "SeccionAduanera" text not null,
  "ClaveContribucion" bigint not null,
  "FormaPago" bigint not null,
  "ImportePago" numeric(12,0) not null,
  "TipoPedimento" bigint not null,
  "FechaPagoReal" timestamp without time zone not null,
  constraint pk_asc_510 primary key ("Patente", "Pedimento", "SeccionAduanera", "ClaveContribucion", "TipoPedimento")
);

create table if not exists asc_511 (
  "Patente" text not null,
  "Pedimento" text not null,
  "SeccionAduanera" text not null,
  "SecuenciaObservacion" bigint not null,
  "Observaciones" text,
  "TipoPedimento" bigint not null,
  "FechaValidacionPagoR" timestamp without time zone not null,
  constraint pk_asc_511 primary key ("Patente", "Pedimento", "SeccionAduanera", "SecuenciaObservacion")
);

create table if not exists asc_512 (
  "Patente" text not null,
  "Pedimento" text not null,
  "SeccionAduanera" text not null,
  "PatenteAduanalOrig" bigint not null,
  "PedimentoOriginal" bigint not null,
  "SeccionAduaneraDespOrig" text not null,
  "DocumentoOriginal" text not null,
  "FechaOperacionOrig" date not null,
  "FraccionOriginal" text not null,
  "UnidadMedida" bigint not null,
  "MercanciaDescargada" numeric(15,3) not null,
  "TipoPedimento" bigint not null,
  "FechaPagoReal" timestamp without time zone not null,
  constraint pk_asc_512 primary key ("Patente", "Pedimento", "SeccionAduanera", "PedimentoOriginal", "FraccionOriginal")
);

create table if not exists asc_520 (
  "Patente" text not null,
  "Pedimento" text not null,
  "SeccionAduanera" text not null,
  "IndentFiscalDestinatario" text not null,
  "NombreDestinatarioMercancia" text not null,
  "CalleDestinatario" text,
  "NumInteriorDestinatario" text,
  "NumExteriorDestinatario" text,
  "CpDestinatario" text,
  "MunicpioDestinatario" text,
  "PaisDestinatario" text not null,
  "FechaPagoReal" timestamp without time zone not null,
  constraint pk_asc_520 primary key ("Patente", "Pedimento", "SeccionAduanera", "IndentFiscalDestinatario")
);

create table if not exists asc_551 (
  "Patente" text not null,
  "Pedimento" text not null,
  "SeccionAduanera" text not null,
  "Fraccion" text not null,
  "SecuenciaFraccion" bigint not null,
  "SubdivisionFraccion" bigint,
  "DescripcionMercancia" text not null,
  "PrecioUnitario" numeric(15,5) not null,
  "ValorAduana" numeric(12,0),
  "ValorComercial" numeric(12,0) not null,
  "ValorDolares" numeric(14,2) not null,
  "CantidadUMComercial" numeric(15,3) not null,
  "UnidadMedidaComercial" bigint not null,
  "CantidadUMTarifa" numeric(15,3) not null,
  "UnidadMedidaTarifa" bigint not null,
  "ValorAgregado" numeric(12,0),
  "ClaveVinculacion" bigint,
  "MetodoValorizacion" bigint,
  "CodigoMercanciaProducto" text,
  "MarcaMercanciaProducto" text,
  "ModeloMercanciaProducto" text,
  "PaisOrigenDestino" text not null,
  "PaisCompradorVendedor" text,
  "EntidadFedOrigen" text,
  "EntidadFedDestino" text,
  "EntidadFedComprador" text,
  "EntidadFedVendedor" text,
  "TipoOperacion" text not null,
  "ClaveDocumento" text not null,
  "FechaPagoReal" timestamp without time zone not null,
  constraint pk_asc_551 primary key ("Patente", "Pedimento", "SeccionAduanera", "Fraccion", "SecuenciaFraccion")
);

create table if not exists asc_552 (
  "Patente" text not null,
  "Pedimento" text not null,
  "SeccionAduanera" text not null,
  "Fraccion" text not null,
  "SecuenciaFraccion" bigint not null,
  "VinNumeroSerie" text not null,
  "KilometrajeVehiculo" bigint,
  "FechaPagoReal" timestamp without time zone not null,
  constraint pk_asc_552 primary key ("Patente", "Pedimento", "SeccionAduanera", "Fraccion", "SecuenciaFraccion", "VinNumeroSerie")
);

create table if not exists asc_553 (
  "Patente" text not null,
  "Pedimento" text not null,
  "SeccionAduanera" text not null,
  "Fraccion" text not null,
  "SecuenciaFraccion" bigint not null,
  "ClavePermiso" text not null,
  "FirmaDescargo" text,
  "NumeroPermiso" text not null,
  "ValorComercialDolares" numeric(14,2),
  "CantidadMUMTarifa" numeric(15,3),
  "FechaPagoReal" timestamp without time zone not null,
  constraint pk_asc_553 primary key ("Patente", "Pedimento", "SeccionAduanera", "Fraccion", "SecuenciaFraccion", "ClavePermiso")
);

create table if not exists asc_554 (
  "Patente" text not null,
  "Pedimento" text not null,
  "SeccionAduanera" text not null,
  "Fraccion" text not null,
  "SecuenciaFraccion" bigint not null,
  "ClaveCaso" text not null,
  "IdentificadorCaso" text,
  "ComplementoCaso" text,
  "FechaPagoReal" timestamp without time zone not null,
  constraint pk_asc_554 primary key ("Patente", "Pedimento", "SeccionAduanera", "Fraccion", "SecuenciaFraccion", "ClaveCaso")
);

create table if not exists asc_555 (
  "Patente" text not null,
  "Pedimento" text not null,
  "SeccionAduanera" text not null,
  "Fraccion" text not null,
  "SecuenciaFraccion" bigint not null,
  "InstitucionEmisora" bigint not null,
  "NumeroCuenta" bigint not null,
  "FolioConstancia" text not null,
  "FechaConstancia" date not null,
  "ClaveGarantia" bigint not null,
  "ValorUnitarioTitulo" numeric(14,4),
  "TotalGarantia" numeric(14,2) not null,
  "CantidadUnidadesMedida" numeric(14,4),
  "TitulosAsignados" numeric(11,4),
  "FechaPagoReal" timestamp without time zone not null,
  constraint pk_asc_555 primary key ("Patente", "Pedimento", "SeccionAduanera", "Fraccion", "SecuenciaFraccion", "NumeroCuenta", "FolioConstancia")
);

create table if not exists asc_556 (
  "Patente" text not null,
  "Pedimento" text not null,
  "SeccionAduanera" text not null,
  "Fraccion" text not null,
  "SecuenciaFraccion" bigint not null,
  "ClaveContribucion" bigint not null,
  "TasaContribucion" numeric(10,5) not null,
  "TipoTasa" bigint not null,
  "FechaPagoReal" timestamp without time zone not null,
  constraint pk_asc_556 primary key ("Patente", "Pedimento", "SeccionAduanera", "Fraccion", "SecuenciaFraccion", "ClaveContribucion")
);

create table if not exists asc_557 (
  "Patente" text not null,
  "Pedimento" text not null,
  "SeccionAduanera" text not null,
  "Fraccion" text not null,
  "SecuenciaFraccion" bigint not null,
  "ClaveContribucion" bigint not null,
  "FormaPago" bigint not null,
  "ImportePago" numeric(12,0) not null,
  "FechaPagoReal" timestamp without time zone not null,
  constraint pk_asc_557 primary key ("Patente", "Pedimento", "SeccionAduanera", "Fraccion", "SecuenciaFraccion", "ClaveContribucion")
);

create table if not exists asc_558 (
  "Patente" text not null,
  "Pedimento" text not null,
  "SeccionAduanera" text not null,
  "Fraccion" text not null,
  "SecuenciaFraccion" bigint not null,
  "SecuenciaObservacion" bigint not null,
  "Observaciones" text,
  "FechaPagoReal" timestamp without time zone not null,
  constraint pk_asc_558 primary key ("Patente", "Pedimento", "SeccionAduanera", "Fraccion", "SecuenciaFraccion", "SecuenciaObservacion")
);

create table if not exists asc_701 (
  "Patente" text not null,
  "Pedimento" text not null,
  "SeccionAduanera" text not null,
  "ClaveDocumento" text not null,
  "FechaPago" date not null,
  "PedimentoAnterior" text not null,
  "PatenteAnterior" text not null,
  "SeccionAduaneraAnterior" text not null,
  "DocumentoAnterior" text not null,
  "FechaOperacionAnterior" date not null,
  "PedimentoOriginal" text,
  "PatenteAduanalOrig" text,
  "SeccionAduaneraDespOrig" text,
  "FechaPagoReal" timestamp without time zone not null,
  constraint pk_asc_701 primary key ("Patente", "Pedimento", "SeccionAduanera", "PedimentoAnterior", "PatenteAnterior", "SeccionAduaneraAnterior")
);

create table if not exists asc_702 (
  "Patente" text not null,
  "Pedimento" text not null,
  "SeccionAduanera" text not null,
  "ClaveContribucion" bigint not null,
  "FormaPago" bigint not null,
  "ImportePago" bigint not null,
  "TipoPedimento" bigint not null,
  "FechaPagoReal" timestamp without time zone not null,
  constraint pk_asc_702 primary key ("Patente", "Pedimento", "SeccionAduanera", "ClaveContribucion", "TipoPedimento")
);

alter table asc_502 add constraint fk_asc_502_asc_501_1 foreign key ("Patente", "Pedimento", "SeccionAduanera") references asc_501 ("Patente", "Pedimento", "SeccionAduanera");
alter table asc_503 add constraint fk_asc_503_asc_501_1 foreign key ("Patente", "Pedimento", "SeccionAduanera") references asc_501 ("Patente", "Pedimento", "SeccionAduanera");
alter table asc_504 add constraint fk_asc_504_asc_501_1 foreign key ("Patente", "Pedimento", "SeccionAduanera") references asc_501 ("Patente", "Pedimento", "SeccionAduanera");
alter table asc_505 add constraint fk_asc_505_asc_501_1 foreign key ("Patente", "Pedimento", "SeccionAduanera") references asc_501 ("Patente", "Pedimento", "SeccionAduanera");
alter table asc_506 add constraint fk_asc_506_asc_501_1 foreign key ("Patente", "Pedimento", "SeccionAduanera") references asc_501 ("Patente", "Pedimento", "SeccionAduanera");
alter table asc_507 add constraint fk_asc_507_asc_501_1 foreign key ("Patente", "Pedimento", "SeccionAduanera") references asc_501 ("Patente", "Pedimento", "SeccionAduanera");
alter table asc_508 add constraint fk_asc_508_asc_501_1 foreign key ("Patente", "Pedimento", "SeccionAduanera") references asc_501 ("Patente", "Pedimento", "SeccionAduanera");
alter table asc_509 add constraint fk_asc_509_asc_501_1 foreign key ("Patente", "Pedimento", "SeccionAduanera") references asc_501 ("Patente", "Pedimento", "SeccionAduanera");
alter table asc_510 add constraint fk_asc_510_asc_501_1 foreign key ("Patente", "Pedimento", "SeccionAduanera") references asc_501 ("Patente", "Pedimento", "SeccionAduanera");
alter table asc_511 add constraint fk_asc_511_asc_501_1 foreign key ("Patente", "Pedimento", "SeccionAduanera") references asc_501 ("Patente", "Pedimento", "SeccionAduanera");
alter table asc_512 add constraint fk_asc_512_asc_501_1 foreign key ("Patente", "Pedimento", "SeccionAduanera") references asc_501 ("Patente", "Pedimento", "SeccionAduanera");
alter table asc_520 add constraint fk_asc_520_asc_501_1 foreign key ("Patente", "Pedimento", "SeccionAduanera") references asc_501 ("Patente", "Pedimento", "SeccionAduanera");
alter table asc_551 add constraint fk_asc_551_asc_501_1 foreign key ("Patente", "Pedimento", "SeccionAduanera") references asc_501 ("Patente", "Pedimento", "SeccionAduanera");
alter table asc_552 add constraint fk_asc_552_asc_551_1 foreign key ("Patente", "Pedimento", "SeccionAduanera", "Fraccion", "SecuenciaFraccion") references asc_551 ("Patente", "Pedimento", "SeccionAduanera", "Fraccion", "SecuenciaFraccion");
alter table asc_553 add constraint fk_asc_553_asc_551_1 foreign key ("Patente", "Pedimento", "SeccionAduanera", "Fraccion", "SecuenciaFraccion") references asc_551 ("Patente", "Pedimento", "SeccionAduanera", "Fraccion", "SecuenciaFraccion");
alter table asc_554 add constraint fk_asc_554_asc_551_1 foreign key ("Patente", "Pedimento", "SeccionAduanera", "Fraccion", "SecuenciaFraccion") references asc_551 ("Patente", "Pedimento", "SeccionAduanera", "Fraccion", "SecuenciaFraccion");
alter table asc_555 add constraint fk_asc_555_asc_551_1 foreign key ("Patente", "Pedimento", "SeccionAduanera", "Fraccion", "SecuenciaFraccion") references asc_551 ("Patente", "Pedimento", "SeccionAduanera", "Fraccion", "SecuenciaFraccion");
alter table asc_556 add constraint fk_asc_556_asc_551_1 foreign key ("Patente", "Pedimento", "SeccionAduanera", "Fraccion", "SecuenciaFraccion") references asc_551 ("Patente", "Pedimento", "SeccionAduanera", "Fraccion", "SecuenciaFraccion");
alter table asc_557 add constraint fk_asc_557_asc_551_1 foreign key ("Patente", "Pedimento", "SeccionAduanera", "Fraccion", "SecuenciaFraccion") references asc_551 ("Patente", "Pedimento", "SeccionAduanera", "Fraccion", "SecuenciaFraccion");
alter table asc_558 add constraint fk_asc_558_asc_551_1 foreign key ("Patente", "Pedimento", "SeccionAduanera", "Fraccion", "SecuenciaFraccion") references asc_551 ("Patente", "Pedimento", "SeccionAduanera", "Fraccion", "SecuenciaFraccion");
alter table asc_701 add constraint fk_asc_701_asc_501_1 foreign key ("Patente", "Pedimento", "SeccionAduanera") references asc_501 ("Patente", "Pedimento", "SeccionAduanera");
alter table asc_702 add constraint fk_asc_702_asc_501_1 foreign key ("Patente", "Pedimento", "SeccionAduanera") references asc_501 ("Patente", "Pedimento", "SeccionAduanera");

create table if not exists carga_log (
  id bigserial primary key,
  started_at timestamp without time zone not null default now(),
  finished_at timestamp without time zone,
  mode text not null,
  dry_run boolean not null default false,
  success boolean not null default false,
  total_rows_loaded bigint not null default 0,
  total_batches bigint not null default 0,
  details_json jsonb
);

commit;
