-- Runs once, on the first start of an empty volume. One database per component.
CREATE DATABASE hapi;
CREATE DATABASE keycloak;
\connect corsia
CREATE EXTENSION IF NOT EXISTS timescaledb;
