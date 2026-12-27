# Зачем сайты солят пароли и намеренно тормозят проверку входа

Раздел: `dev`
Слаг: `why-passwords-are-never-stored-and-how-salted-hashes-work`

Угол: Гонка вооружений вокруг файла паролей: от раннего Unix passwd и 12-битной соли Морриса с Томпсоном (1979) через радужные таблицы Охслина (2003) к намеренно медленным и требовательным к памяти функциям bcrypt (1999), scrypt (2009) и Argon2id (2015), плюс современные рекомендации OWASP и NIST SP 800-63B-4 (с оговоркой, что хеш замедляет взлом после утечки, но не защищает от предсказуемого пароля и онлайн-подбора без лимитов).

## Источники (Stage R)

1. Salt (cryptography) — Wikipedia (Unix passwd, Morris & Thompson 1979) — https://en.wikipedia.org/wiki/Salt_(cryptography) (Sections: History / Unix, Benefits, Common mistakes)
2. Rainbow table — Wikipedia (Philippe Oechslin 2003) — https://en.wikipedia.org/wiki/Rainbow_table (Sections: Background, Precomputed hash chains, Rainbow tables, Defense against rainbow tables)
3. Provos & Mazières (1999) — A Future-Adaptable Password Scheme (USENIX ATC '99) — https://www.usenix.org/legacy/events/usenix99/provos/provos.pdf (Abstract, Eksblowfish, bcrypt, cost factor)
4. RFC 7914 — The scrypt Password-Based Key Derivation Function (Percival & Josefsson, 2016) — https://datatracker.ietf.org/doc/html/rfc7914 (Abstract, Section 1 (Introduction), Section 2 (Parameters), Section 6 (scrypt Algorithm))
5. RFC 9106 — Argon2 Memory-Hard Function for Password Hashing (Biryukov et al., 2021) — https://datatracker.ietf.org/doc/html/rfc9106 (Abstract, Section 1 (Introduction, PHC 2015), Section 3 (Argon2d/2i/2id), Section 4 (Parameter Choice))
6. OWASP Password Storage Cheat Sheet — https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html (Password Hashing Algorithms (Argon2id, scrypt, bcrypt, PBKDF2), Salting, Peppering, Work Factors)
7. NIST SP 800-63B-4 — Digital Identity Guidelines: Authentication and Authenticator Management — https://pages.nist.gov/800-63-4/sp800-63b.html (Section 3.1.1 / Memorized Secret Verifiers (salt length, memory-hard hashing, additional verifier secret))
