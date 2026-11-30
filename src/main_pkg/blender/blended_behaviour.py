

class BlendedControlFlow:
    def __init__(self, LiDAR_crisp: list, camera_crisps: list):
        self.LiDAR_crisp = LiDAR_crisp
        self.camera_crisps = camera_crisps


    def recommend_action_OA(oa_flc: dict):
        """
        Calculate recommended action for Obstacle Avoidance Fuzzy Logic
        Control.

        :params oa_flc: Fuzzy Logic Controller for Obstacle Avoidance.
        :returns: recommended action.
        """
        pass


    def recommend_action_REF(ref_flc: dict):
        """
        Calculate recommended action for Right-Edge-Following behaviour Fuzzy 
        Logic Control.

        :params reg_flc: Fuzzy Logic Controller for Right-Edge-Following behaviour.
        :returns: recommended action.
        """
        pass


    def recommend_action_GS(gs_flc: dict):
        """
        Calculate recommended action for Goal-Seeking behaviour Fuzzy Logic
        Control.

        :params gs_fl: Fuzzy Logic Controller for Goal-Seeking behaviour.
        :returns: recommended action.
        """
        pass

    def _get_context(context_inputs: list):
        """
        Get specific context from sensors, e.g. front distance or whether
        the target is visible.

        :params context_inputs: list of floats representing context data.
        """
        pass

    def blend():
        """
        Calculate final blended control flow.
        """

        #SET numerator TO (recommended_action_OA * Weight_OA) +
        #                 (recommended_action_REF * Weight_REF) +
        #                 (recommended_action_GS * Weight_GS)
        
        #SET denominator TO Weight_OA + Weight_REF + Weight_GS
        
        #IF denominator IS GREATER THAN 0
        
        #SET final_action TO numerator/denominator
        
        #ELSE
        
        #SET final_action TO 0 // Or other default action
        
        #REPEAT ABOVE for angular or linear
        
        #EXECUTE final_actions on the robot

        pass

