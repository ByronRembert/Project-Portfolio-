using System;
using System.Collections.Generic;
using System.IO;
using System.Net.Cache;
using CourseRegistration.Models;
using CourseRegistration.Repository;
using System.Linq;
namespace CourseRegistration.Services
{
    public class CourseServices : ICourseServices
    {
      private readonly ICourseRepository _repo;

      public CourseServices(ICourseRepository courseRepo) {
        _repo=courseRepo;
      }
       

        
    
        
       
      
        
        
      

public List<Course> GetAllCourses() {
  List<Course> theCourses = _repo.GetAllCourses().ToList<Course>();
  return theCourses;
}



public List<CourseOffering> GetOfferings() {
 return _repo.Offerings;
}

public Course GetCourseByName(string name) {
  Course c = _repo.GetCourseByName(name);
  return c;
}

public Course AddCourse(Course newCourse)
{
    return _repo.InsertCourse(newCourse);

}

public void UpdateCourse(string name, Course c)
{
  _repo.UpdateCourse(name, c);
}

public void DeleteCourse(string name)
{
  _repo.DeleteCourse(name);
}

public IEnumerable<CoreGoal> GetAllCoreGoals()
{
  List<CoreGoal> theCoreGoals = _repo.GetAllCoreGoals().ToList<CoreGoal>();
  return theCoreGoals;
}

public CoreGoal GetCoreGoalById(string Id)
{
  CoreGoal c = _repo.GetCoreGoalById(Id);
  return c;
}

public CoreGoal InsertCoreGoal(CoreGoal c)
{
  return _repo.InsertCoreGoal(c);
} 


public void UpdateCoreGoal(string Id, CoreGoal c) 
{
  _repo.UpdateCoreGoal(Id, c);
}

public void DeleteCoreGoal(string Id)
{
  _repo.DeleteCoreGoal(Id);
}
    } 
      }
