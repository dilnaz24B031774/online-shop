# Aim and objectives

## Problem and users
Customers in Kazakhstan want to buy clothes, shoes, books and other goods online in their own language (English, Russian or Kazakh) and to be sure that payment, delivery, cancellation and refund work reliably. Small sellers need a simple system where the whole order cycle and the catalogue can be managed in one admin panel.

## Aim
To develop a multilingual web information system "SaudaGo" that covers the full online-shopping cycle — from catalogue search to payment, delivery tracking and refund — with reliable data handling.

## Objectives
1. Implement registration and JWT login with roles (customer, manager, administrator) and login protection.
2. Provide a catalogue of 15 categories with search, filters and sorting, and product data in three languages (EN / RU / KK).
3. Implement cart and checkout so that the order, the payment and the stock update are saved in one database transaction.
4. Allow a customer to cancel an order and get a refund, with the stock returned and a notification sent.
5. Provide an admin and staff panel to manage products, orders, payments, refunds, promo codes and complaints.
6. Describe the data in a PostgreSQL schema with constraints and an ER diagram, and cover the business rules with automated tests.
