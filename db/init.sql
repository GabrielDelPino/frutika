-- Rol de la aplicación: NO es superusuario, por lo que las políticas RLS se le aplican.
CREATE ROLE frutika LOGIN PASSWORD 'frutika' CREATEDB;
CREATE DATABASE frutika OWNER frutika;
