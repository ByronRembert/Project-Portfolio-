using Microsoft.AspNetCore.Mvc;
using CourseRegistration.Models;
using CourseRegistration.Services;
using CourseRegistration.Repository;
using System.Linq.Expressions;
namespace CourseRegistration.Controllers 
{
[ApiController]
[Route("[controller]")]
public class CourseController : ControllerBase
{
    
   private ICourseServices _courseServices;

   private ICourseRepository _courseRepository;
   private List<Course> _courses;
   private List<CourseOffering> _offerings;
   private List<CoreGoal> _goals;
    public CourseController(ICourseServices courseServices, ICourseRepository courseRepository)
    {
      _courseServices = courseServices;
      _courseRepository = courseRepository;
      _courses = _courseServices.GetAllCourses();
      //_offerings = _courseServices.GetOfferings();
      _goals = _courseRepository.Goals;
    }
    

    [HttpGet]
    public IActionResult GetAllCourses()
    {
       try 
       {
       
       IEnumerable<Course> list = _courseServices.GetAllCourses();
       if (list != null) return Ok(list);
       else return BadRequest();

       }
       catch (Exception ex)
       {
        return StatusCode(500, "Internal server error");
       }
    }

    [HttpGet("{name}", Name ="GetCourseByName")]
    public IActionResult GetCourseByName(string name)
    {

        try 
        {
            Course c = _courseServices.GetCourseByName(name);
            if(c != null) return Ok(c);
            else return BadRequest();


        }
        catch (Exception ex)
        {
            return StatusCode(500, "Internal server error");
        }

    

    }


   [HttpGet("dept/")]
    public IActionResult GetCourseByDept(string dept)
    {
         
          foreach(CourseOffering c in _offerings) 
    {
        if(c.Department.Equals(dept))
            return Ok(c);
    };
        return BadRequest();

    }








 [HttpPut("{name}")]
    public IActionResult UpdateCourse(string name, Course c)
    {
        if (c!=null)
        _courseServices.UpdateCourse(name, c);
        return NoContent();
     
    }



[HttpDelete("{name}")]
public IActionResult DeleteCourse(string name) 
{
    _courseServices.DeleteCourse(name);
    return NoContent();
}
 
   






[HttpPost]

public IActionResult AddCourse(Course c)
{
   try
   {
     Course returnedCourse = _courseServices.AddCourse(c);

     if(c!=null) return CreatedAtRoute("GetCourseByName", new {name=returnedCourse.Name}, returnedCourse);
     else return BadRequest();
   }
   catch (Exception ex)
   {
    return StatusCode(500, "Internal server error");
   }
}




}
}
