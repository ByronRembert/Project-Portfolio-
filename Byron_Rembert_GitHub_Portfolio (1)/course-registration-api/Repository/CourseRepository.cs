using System;
using System.Collections.Generic;
using System.Diagnostics.Contracts;
using System.Net;
using System.Security.Cryptography.X509Certificates;
using CourseRegistration.Models;
using CourseRegistration.Services;
using MySql.Data;
using MySql.Data.MySqlClient;
namespace CourseRegistration.Repository
{

    public interface ICourseRepository {
        List<Course> Courses {get;set;}

        List<CoreGoal> Goals {get;set;}

        List<CourseOffering> Offerings {get;set;}
        // new methods
        public IEnumerable<Course> GetAllCourses();

        public Course GetCourseByName(string name );

        public Course InsertCourse(Course newCourse);

        public void UpdateCourse(string name, Course c);

        public void DeleteCourse(string name);
        public IEnumerable<CoreGoal> GetAllCoreGoals();

        public CoreGoal GetCoreGoalById(string Id);

        public CoreGoal InsertCoreGoal(CoreGoal c);

        public void UpdateCoreGoal(string Id, CoreGoal c);

        public void DeleteCoreGoal(string Id);
    }
    
    
    

     

    
    public class CourseRepository : ICourseRepository {
        public List<Course> Courses {get;set;}
        public List<CoreGoal> Goals {get;set;}
        public List<CourseOffering> Offerings {get;set;}

        private MySqlConnection _connection;
         
       
          
        public CourseRepository() {
            string connectionString = Environment.GetEnvironmentVariable("COURSE_DB")
                ?? throw new InvalidOperationException("Set COURSE_DB before running the API.");
            _connection = new MySqlConnection(connectionString);
            _connection.Open();
        }

        ~CourseRepository() {
            _connection?.Close();
        }

        public IEnumerable<Course> GetAllCourses() {
            var statement = "Select * from Courses";
            var command = new MySqlCommand(statement, _connection);
            var results = command.ExecuteReader();

            List<Course> newList = new List<Course>(25);

            while(results.Read()) {
                Course c = new Course {
                    Name = (string)results[0],
                    Title = (string)results[1],
                    Credits = (double)results[2],
                    Description = (string)results[3],
                };
                newList.Add(c);
            }
            results.Close();
            return newList;
        }


    public Course GetCourseByName(string name) {
        var statement = "Select * from Courses where Name=@newName";
        var command = new MySqlCommand(statement, _connection);
        command.Parameters.AddWithValue("@newName", name);
        var results = command.ExecuteReader();
        if(results.Read()) {
                Course c = new Course {
                    Name = (string)results[0],
                    Title = (string)results[1],
                    Credits = (double)results[2],
                    Description = (string)results[3],
                };
                results.Close();
                return c;
            }
            results.Close();
            return null;
    }

    public Course InsertCourse(Course newCourse) 
    {

    var statement = "INSERT into Courses (Name, Title,Credits,Description) values (@newName, @newTitle, @newCredits, @newDescription)";

    var command = new MySqlCommand(statement, _connection);
    command.Parameters.AddWithValue("@newName", newCourse.Name);
    command.Parameters.AddWithValue("@newTitle", newCourse.Title);
    command.Parameters.AddWithValue("@newCredits", newCourse.Credits);
    command.Parameters.AddWithValue("@newDescription", newCourse.Description);

    int result = command.ExecuteNonQuery();

    if(result == 1)
    return newCourse;
    else 
        return null;
    }




    public void UpdateCourse(string name, Course c) 
        {
        var statement = "Update Courses Set Name=@newName, Title=@newTitle, Credits=@newCredits, Description=@newDescription Where Name=@updateName";
        var command = new MySqlCommand(statement, _connection);
        command.Parameters.AddWithValue("@newName", c.Name);
        command.Parameters.AddWithValue("@newTitle", c.Title);
        command.Parameters.AddWithValue("@newCredits", c.Credits);
        command.Parameters.AddWithValue("@newDescription", c.Description);
        command.Parameters.AddWithValue("@updateName", name);

        int results = command.ExecuteNonQuery();

        }



    public void DeleteCourse(string name) 
    {
        var statement = "Delete from Courses where Name = @newName";
        var command = new MySqlCommand(statement, _connection);
        command.Parameters.AddWithValue("@newName", name);

        int results = command.ExecuteNonQuery();

    }



     public IEnumerable<CoreGoal> GetAllCoreGoals() {
            var statement = "Select * from CoreGoals";
            var command = new MySqlCommand(statement, _connection);
            var results = command.ExecuteReader();

            List<CoreGoal> newList = new List<CoreGoal>(25);

            while(results.Read()) {
                CoreGoal c = new CoreGoal {
                    Id = (string)results[0],
                    Name = (string)results[1],
                    Description = (string)results[2],
                };
                newList.Add(c);
            }
            results.Close();
            return newList;
        }



    public CoreGoal GetCoreGoalById(string Id) {
        var statement = "Select * from CoreGoals where Id=@newId";
        var command = new MySqlCommand(statement, _connection);
        command.Parameters.AddWithValue("@newId", Id);
        var results = command.ExecuteReader();
        if(results.Read()) {
                CoreGoal c = new CoreGoal {
                    Id = (string)results[0],
                    Name = (string)results[1],
                    Description = (string)results[2],
                };
                results.Close();
                return c;
            }
            results.Close();
            return null;
    }
    


public CoreGoal InsertCoreGoal(CoreGoal c) 
    {

    var statement = "INSERT into CoreGoals (Id,Name,Description) values (@newId, @newName, @newDescription)";

    var command = new MySqlCommand(statement, _connection);
    command.Parameters.AddWithValue("@newId", c.Id);
    command.Parameters.AddWithValue("@newName", c.Name);
    command.Parameters.AddWithValue("@newDescription", c.Description);
    

    int result = command.ExecuteNonQuery();

    if(result == 1)
    return c;
    else 
        return null;
    }




public void UpdateCoreGoal(string Id, CoreGoal c) 
        {
        var statement = "Update CoreGoals Set Id=@newId, Name=@newName, Description=@newDescription Where Id=@updateId";
        var command = new MySqlCommand(statement, _connection);
        command.Parameters.AddWithValue("@newId", c.Id);
        command.Parameters.AddWithValue("@newName", c.Name);
        command.Parameters.AddWithValue("@newDescription", c.Description);
        command.Parameters.AddWithValue("@updateId", c.Id);

        int results = command.ExecuteNonQuery();

        }


public void DeleteCoreGoal(string Id) 
    {
        var statement = "Delete from CoreGoals where Id = @newId";
        var command = new MySqlCommand(statement, _connection);
        command.Parameters.AddWithValue("@newId", Id);

        int results = command.ExecuteNonQuery();

    }




        








    }
}
