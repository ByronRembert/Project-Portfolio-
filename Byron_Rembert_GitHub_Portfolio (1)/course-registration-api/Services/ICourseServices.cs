using System;
using System.Collections.Generic;
using CourseRegistration.Models;
using CourseRegistration.Repository;

namespace CourseRegistration.Services 
{

    public interface ICourseServices {


       
    public List<Course> GetAllCourses();

    public Course GetCourseByName(string name);

    public Course AddCourse(Course newCourse);

    public void UpdateCourse(string name, Course c);

    public void DeleteCourse(string name);

    public IEnumerable<CoreGoal> GetAllCoreGoals();

    public CoreGoal GetCoreGoalById(string Id);

    public CoreGoal InsertCoreGoal(CoreGoal c);

    public void UpdateCoreGoal(string Id, CoreGoal c);

    public void DeleteCoreGoal(string Id);
       
        
       
        
    }
}
