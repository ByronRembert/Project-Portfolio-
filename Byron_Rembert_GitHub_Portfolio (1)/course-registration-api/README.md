# Course Registration API

This ASP.NET Core application manages courses and general education goals in a MySQL catalog. Follow a request from the [course controller](Controllers/CourseController.cs) through the [service](Services/CourseServices.cs) to the [repository](Repository/CourseRepository.cs). The repository binds user input to SQL parameters.

## Local demonstration

1. Install the .NET 8 SDK and MySQL 8. Create a fresh local database and run [schema.sql](schema.sql) in it. This demo schema was added for the portfolio based on the column order and data types in the C# code.
2. Set the environment variable `COURSE_DB` in your local shell to a MySQL connection string for that database. Use a dedicated local account. Keep connection details out of Git.
3. From this directory, run `dotnet restore` and then `dotnet run --urls http://127.0.0.1:5080`.
4. Open [the sample course](http://127.0.0.1:5080/Course/DEMO101) or [the course list](http://127.0.0.1:5080/Course).

This is a local coursework demo with no authentication. The portfolio version reads configuration from the environment and omits the default weather sample. The original service uses a shared database connection, so keep requests sequential.
