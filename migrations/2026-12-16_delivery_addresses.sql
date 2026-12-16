-- =============================================================================
-- Delivery addresses on box labels + a record of the labels generated
-- =============================================================================
-- Run ONCE in the Supabase SQL editor (Dashboard → SQL editor → New query),
-- BEFORE deploying the matching app version. Safe to run again.
--
--   1. delivery_addresses   saved "ENTREGAR A" name + address, several per client
--   2. label_prints         one row per label run: lote, client, address, boxes
--                           (gives forward traceability: lote → who received it)
-- =============================================================================

CREATE TABLE IF NOT EXISTS delivery_addresses (
    id            UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    client_name   TEXT        NOT NULL CHECK (btrim(client_name) <> ''),
    address_label TEXT        NOT NULL DEFAULT 'Principal',   -- e.g. "Almacén", "Tienda Salamanca"
    address       TEXT        NOT NULL CHECK (btrim(address) <> ''),  -- street, postcode, city (multi-line)
    active        BOOLEAN     NOT NULL DEFAULT TRUE,
    last_used_at  TIMESTAMPTZ,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (client_name, address_label)
);

CREATE TABLE IF NOT EXISTS label_prints (
    id                 UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    printed_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
    lote_number        TEXT        NOT NULL,
    production_run_id  TEXT,
    client_name        TEXT,        -- NULL = no recipient on the label
    address_label      TEXT,
    address_text       TEXT,        -- copied, so later edits to the address list don't rewrite history
    n_labels           INTEGER     NOT NULL
);

CREATE INDEX IF NOT EXISTS label_prints_lote_idx    ON label_prints (lote_number);
CREATE INDEX IF NOT EXISTS label_prints_printed_idx ON label_prints (printed_at);

-- No policies on purpose: only the app's service key (server side) can use them.
ALTER TABLE delivery_addresses ENABLE ROW LEVEL SECURITY;
ALTER TABLE label_prints       ENABLE ROW LEVEL SECURITY;
