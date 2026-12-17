using Microsoft.AspNetCore.Mvc;
using CourseRegistration.Models;
using CourseRegistration.Services;
using CourseRegistration.Repository;
using System.Linq.Expressions;
namespace CourseRegistration.Controllers 
{
[ApiController]
[Route("[controller]")]
public class CoreGoalController : ControllerBase
{
    
   private ICourseServices _courseServices;
   private ICourseRepository _courseRepository;
   private List<Course> _courses;
   private List<CourseOffering> _offerings;
   private List<CoreGoal> _goals;
    public CoreGoalController(ICourseServices courseServices, ICourseRepository courseRepository)
    {
      _courseServices = courseServices;
      _courseRepository = courseRepository;
      _goals = _courseRepository.Goals;
    }

[HttpGet]
    public IActionResult GetAllCoreGoals()
    {
       try 
       {
       IEnumerable<CoreGoal> list = _courseServices.GetAllCoreGoals();
       if (list != null) return Ok(list);
       else return BadRequest();

       }
       catch (Exception ex)
       {
        return StatusCode(500, "Internal server error");
       }
    }



    [HttpGet("{Id}", Name ="GetCoreGoalById")]
    public IActionResult GetCoreGoalById(string Id)
    {

        try 
        {
            CoreGoal c = _courseServices.GetCoreGoalById(Id);
            if(c != null) return Ok(c);
            else return BadRequest();

        }
        catch (Exception ex)
        {
            return StatusCode(500, "Internal server error");
        }

    

    }


[HttpPost]

public IActionResult AddCoreGoal(CoreGoal c)
{
   try
   {
     CoreGoal returnedCoregoal = _courseServices.InsertCoreGoal(c);

     if(c!=null) return CreatedAtRoute("GetCoreGoalById", new {Id=returnedCoregoal.Id}, returnedCoregoal);
     else return BadRequest();
   }
   catch (Exception ex)
   {
    return StatusCode(500, "Internal server error");
   }
}


[HttpPut("{Id}")]
    public IActionResult UpdateCoreGoal(string Id, CoreGoal c)
    {
        if (c!=null)
        _courseServices.UpdateCoreGoal(Id, c);
        return NoContent();
     
    }



[HttpDelete("{Id}")]
public IActionResult DeleteCoreGoal(string Id) 
{
    _courseServices.DeleteCoreGoal(Id);
    return NoContent();
}



    }
}
