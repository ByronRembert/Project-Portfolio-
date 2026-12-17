-- Local demo schema inferred from the repository's column order.
-- Use a fresh, disposable database.
CREATE TABLE Courses (
    Name VARCHAR(80) PRIMARY KEY,
    Title VARCHAR(255) NOT NULL,
    Credits DOUBLE NOT NULL,
    Description TEXT NOT NULL
);
CREATE TABLE CoreGoals (
    Id VARCHAR(80) PRIMARY KEY,
    Name VARCHAR(255) NOT NULL,
    Description TEXT NOT NULL
);
INSERT INTO Courses VALUES ('DEMO101','Introduction to Programming',3,'Example catalog entry');
INSERT INTO CoreGoals VALUES ('DEMO','Quantitative reasoning','Example learning goal');
